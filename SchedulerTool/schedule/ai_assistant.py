import json
import logging
import urllib.error
import urllib.request
import uuid

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction

from gyms.models import CoachVacation, GymMembership
from .models import GymClass, ScheduleAuditLog
from .services import get_class_start_datetime, get_coach_vacation_on_date

logger = logging.getLogger(__name__)

DEFAULT_CLASS_DURATION_MINUTES = 45


def _norm_time(time_label):
    return ' '.join((time_label or '').strip().lower().split())


def _classes_overlap(cls_a, cls_b, duration_minutes=DEFAULT_CLASS_DURATION_MINUTES):
    """Return True if two GymClass objects on the same date overlap in time."""
    if cls_a.pk == cls_b.pk or cls_a.date != cls_b.date:
        return False
    start_a = get_class_start_datetime(cls_a)
    start_b = get_class_start_datetime(cls_b)
    if start_a is not None and start_b is not None:
        return abs((start_a - start_b).total_seconds()) < duration_minutes * 60
    return _norm_time(cls_a.time_label) == _norm_time(cls_b.time_label)


def _coach_display(user, memberships_by_uid):
    m = memberships_by_uid.get(user.id)
    if m:
        return {
            'id': user.id,
            'name': m.display_name,
            'initials': m.initials,
            'color': m.coach_color or '#64748b',
        }
    name = user.first_name or user.username.capitalize()
    return {
        'id': user.id,
        'name': name,
        'initials': name[:2].upper(),
        'color': '#64748b',
    }


def _build_week_coach_context(gym, week_classes):
    memberships = list(
        GymMembership.objects.filter(gym=gym, status=GymMembership.STATUS_ACTIVE)
        .select_related('user', 'user__profile')
        .order_by('user__first_name', 'user__username')
    )
    memberships_by_uid = {m.user_id: m for m in memberships}
    weekly_counts = {m.user_id: 0 for m in memberships}
    classes_by_uid_date = {}

    for cls in week_classes:
        for cid in (cls.coach_1_id, cls.coach_2_id):
            if cid:
                weekly_counts[cid] = weekly_counts.get(cid, 0) + 1
                classes_by_uid_date.setdefault((cid, cls.date), []).append(cls)

    return memberships, memberships_by_uid, weekly_counts, classes_by_uid_date


def find_eligible_coaches(
    cls,
    slot_index,
    memberships,
    memberships_by_uid,
    weekly_counts,
    classes_by_uid_date,
    vac_map,
    exclude_coach_ids=None,
    limit=3,
):
    """Recommend eligible coaches for `cls` sorted by lighter weekly workload."""
    exclude_ids = set(exclude_coach_ids or ())
    other_coach_id = cls.coach_2_id if slot_index == 0 else cls.coach_1_id
    if other_coach_id:
        exclude_ids.add(other_coach_id)

    candidates = []
    for m in memberships:
        uid = m.user_id
        if uid in exclude_ids:
            continue
        if (uid, cls.date) in vac_map:
            continue
        day_classes = classes_by_uid_date.get((uid, cls.date), [])
        if any(_classes_overlap(cls, other) for other in day_classes):
            continue

        info = _coach_display(m.user, memberships_by_uid)
        count = weekly_counts.get(uid, 0)
        candidates.append(
            {
                'coach_id': uid,
                'name': info['name'],
                'initials': info['initials'],
                'color': info['color'],
                'weekly_class_count': count,
                'reason': (
                    f'Available with no conflicts or vacation; '
                    f'{count} {"class" if count == 1 else "classes"} this week.'
                ),
            }
        )

    candidates.sort(key=lambda c: (c['weekly_class_count'], c['name'].lower()))
    return candidates[:limit]


def analyze_week_schedule(gym, selected_week):
    """Deterministically analyze `selected_week` for `gym` using live Spotter records."""
    week_start = selected_week['week_start']
    week_end = selected_week['days'][-1]['date']

    week_classes = list(
        GymClass.objects.filter(gym=gym, week_start=week_start)
        .select_related('coach_1__profile', 'coach_2__profile', 'released_by_1', 'released_by_2')
        .order_by('date', 'row_order', 'time_label')
    )

    vacations = list(
        CoachVacation.objects.filter(
            gym=gym,
            start_date__lte=week_end,
            end_date__gte=week_start,
        )
    )
    vac_map = {}
    for vac in vacations:
        for d_obj in selected_week['days']:
            dt = d_obj['date']
            if vac.start_date <= dt <= vac.end_date:
                vac_map[(vac.coach_id, dt)] = vac

    memberships, memberships_by_uid, weekly_counts, classes_by_uid_date = _build_week_coach_context(
        gym, week_classes
    )

    issues = []

    def _class_label(cls):
        title = f' · {cls.class_name}' if cls.class_name else ''
        return f'{cls.date.strftime("%a, %b")} {cls.date.day} · {cls.time_label}{title}'

    for cls in week_classes:
        req = cls.required_coaches or 2

        # 1. Coaches assigned during registered vacation dates
        for slot_index, coach in ((0, cls.coach_1), (1, cls.coach_2)):
            if coach is None:
                continue
            vac = vac_map.get((coach.id, cls.date))
            if vac is not None:
                c_info = _coach_display(coach, memberships_by_uid)
                recs = find_eligible_coaches(
                    cls,
                    slot_index,
                    memberships,
                    memberships_by_uid,
                    weekly_counts,
                    classes_by_uid_date,
                    vac_map,
                    exclude_coach_ids={coach.id},
                )
                issues.append(
                    {
                        'issue_id': f'vac-{cls.id}-{slot_index}',
                        'class_id': cls.id,
                        'slot_index': slot_index,
                        'date': cls.date.isoformat(),
                        'row_order': cls.row_order,
                        'class_label': _class_label(cls),
                        'issue_type': 'vacation_conflict',
                        'issue_type_label': 'Vacation Conflict',
                        'severity': 'red',
                        'explanation': (
                            f'{c_info["name"]} is scheduled in Coach {slot_index + 1} '
                            f'during registered vacation ({vac.start_date:%b %d} – {vac.end_date:%b %d}).'
                        ),
                        'recommended_action': (
                            f'Replace {c_info["name"]} with an available coach.'
                            if recs
                            else f'No eligible replacement coaches are available for {c_info["name"]}.'
                        ),
                        'recommendations': recs,
                    }
                )

        # 2. Overlapping class assignments for the same coach
        for slot_index, coach in ((0, cls.coach_1), (1, cls.coach_2)):
            if coach is None:
                continue
            day_classes = classes_by_uid_date.get((coach.id, cls.date), [])
            overlapping = [other for other in day_classes if _classes_overlap(cls, other)]
            if overlapping:
                c_info = _coach_display(coach, memberships_by_uid)
                other_labels = ', '.join(f'{o.time_label}' for o in overlapping)
                recs = find_eligible_coaches(
                    cls,
                    slot_index,
                    memberships,
                    memberships_by_uid,
                    weekly_counts,
                    classes_by_uid_date,
                    vac_map,
                    exclude_coach_ids={coach.id},
                )
                issues.append(
                    {
                        'issue_id': f'overlap-{cls.id}-{slot_index}',
                        'class_id': cls.id,
                        'slot_index': slot_index,
                        'date': cls.date.isoformat(),
                        'row_order': cls.row_order,
                        'class_label': _class_label(cls),
                        'issue_type': 'overlapping_assignment',
                        'issue_type_label': 'Overlapping Assignment',
                        'severity': 'red',
                        'explanation': (
                            f'{c_info["name"]} is double-booked in Coach {slot_index + 1} '
                            f'(also scheduled at {other_labels} on {cls.date:%b %d}).'
                        ),
                        'recommended_action': (
                            f'Reassign Coach {slot_index + 1} to resolve the overlap.'
                            if recs
                            else 'No eligible replacement coaches are free at this time.'
                        ),
                        'recommendations': recs,
                    }
                )

        # 3. Classes with released assignments not yet claimed (still covered by releasing coach)
        for slot_index, (coach, open_flag) in enumerate(
            ((cls.coach_1, cls.coach_1_open_to_release), (cls.coach_2, cls.coach_2_open_to_release))
        ):
            if coach is not None and open_flag:
                c_info = _coach_display(coach, memberships_by_uid)
                recs = find_eligible_coaches(
                    cls,
                    slot_index,
                    memberships,
                    memberships_by_uid,
                    weekly_counts,
                    classes_by_uid_date,
                    vac_map,
                    exclude_coach_ids={coach.id},
                )
                issues.append(
                    {
                        'issue_id': f'release-{cls.id}-{slot_index}',
                        'class_id': cls.id,
                        'slot_index': slot_index,
                        'date': cls.date.isoformat(),
                        'row_order': cls.row_order,
                        'class_label': _class_label(cls),
                        'issue_type': 'unclaimed_release',
                        'issue_type_label': 'Unclaimed Release',
                        'severity': 'yellow',
                        'explanation': (
                            f'{c_info["name"]} offered up Coach {slot_index + 1} for a sub, '
                            f'and no teammate has claimed it yet.'
                        ),
                        'recommended_action': (
                            f'Assign a replacement coach to relieve {c_info["name"]}.'
                            if recs
                            else 'No eligible replacement coaches are available right now.'
                        ),
                        'recommendations': recs,
                    }
                )

        # 4. Incomplete staffing / missing required coaches
        if cls.needs_coach:
            open_slots = []
            if cls.coach_1 is None:
                open_slots.append(0)
            if req >= 2 and cls.coach_2 is None:
                open_slots.append(1)
            # If 1-coach class has neither slot filled, open_slots has [0]
            if not open_slots:
                open_slots = [0]

            missing_count = cls.open_positions_count
            is_critical = cls.assigned_coaches_count == 0
            for slot_index in open_slots[:missing_count]:
                rel_by = cls.released_by_1 if slot_index == 0 else cls.released_by_2
                recs = find_eligible_coaches(
                    cls,
                    slot_index,
                    memberships,
                    memberships_by_uid,
                    weekly_counts,
                    classes_by_uid_date,
                    vac_map,
                )
                if rel_by is not None:
                    rel_name = _coach_display(rel_by, memberships_by_uid)['name']
                    issue_type = 'unclaimed_release'
                    issue_label = 'Released Shift Unclaimed'
                    explanation = (
                        f'{rel_name} released Coach {slot_index + 1}, leaving this slot open '
                        f'({cls.assigned_coaches_count}/{req} coaches assigned).'
                    )
                else:
                    issue_type = 'incomplete_staffing'
                    issue_label = 'No Coaches Assigned' if is_critical else 'Missing Required Coach'
                    explanation = (
                        f'Coach {slot_index + 1} is unassigned '
                        f'({cls.assigned_coaches_count}/{req} required coaches assigned).'
                    )

                issues.append(
                    {
                        'issue_id': f'missing-{cls.id}-{slot_index}',
                        'class_id': cls.id,
                        'slot_index': slot_index,
                        'date': cls.date.isoformat(),
                        'row_order': cls.row_order,
                        'class_label': _class_label(cls),
                        'issue_type': issue_type,
                        'issue_type_label': issue_label,
                        'severity': 'red' if is_critical else 'yellow',
                        'explanation': explanation,
                        'recommended_action': (
                            f'Assign an eligible coach to Coach {slot_index + 1}.'
                            if recs
                            else f'No eligible coaches are available for Coach {slot_index + 1}.'
                        ),
                        'recommendations': recs,
                    }
                )

    severity_rank = {'red': 0, 'yellow': 1, 'green': 2}
    issues.sort(key=lambda item: (severity_rank.get(item['severity'], 9), item['date'], item['row_order']))

    red_count = sum(1 for i in issues if i['severity'] == 'red')
    yellow_count = sum(1 for i in issues if i['severity'] == 'yellow')
    covered_count = sum(1 for c in week_classes if c.is_fully_staffed)
    overall_status = 'green' if not issues else ('red' if red_count > 0 else 'yellow')

    if not issues:
        deterministic_summary = (
            f'All {len(week_classes)} classes for {selected_week["range_label"]} are fully staffed '
            f'with zero conflicts or vacation overlaps.'
        )
    else:
        deterministic_summary = (
            f'Detected {len(issues)} staffing {"issue" if len(issues) == 1 else "issues"} across '
            f'{len(week_classes)} classes ({red_count} critical, {yellow_count} needing attention).'
        )

    return {
        'analysis_id': uuid.uuid4().hex[:12],
        'week_key': selected_week['week_key'],
        'week_title': selected_week['title'],
        'week_range': selected_week['range_label'],
        'overall_status': overall_status,
        'stats': {
            'total_classes': len(week_classes),
            'covered_classes': covered_count,
            'issues_count': len(issues),
            'red_count': red_count,
            'yellow_count': yellow_count,
        },
        'deterministic_summary': deterministic_summary,
        'issues': issues,
    }


def _call_openai_json(messages_payload):
    api_key = getattr(settings, 'OPENAI_API_KEY', '').strip()
    model = getattr(settings, 'OPENAI_MODEL', 'gpt-4o-mini').strip() or 'gpt-4o-mini'
    if not api_key:
        return None, 'OPENAI_API_KEY is not configured.'

    body = json.dumps(
        {
            'model': model,
            'temperature': 0.2,
            'response_format': {'type': 'json_object'},
            'messages': messages_payload,
        }
    ).encode('utf-8')
    req = urllib.request.Request(
        'https://api.openai.com/v1/chat/completions',
        data=body,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'SpotterAI/1.0',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        content = data['choices'][0]['message']['content']
        return json.loads(content), None
    except (urllib.error.HTTPError, urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
        logger.warning('Spotter AI LLM request failed: %s', exc)
        return None, 'AI service is currently unavailable.'


def enrich_with_llm(analysis, gym_name):
    """Use an LLM to interpret structured Spotter analysis results into plain-language guidance."""
    compact_issues = [
        {
            'issue_id': i['issue_id'],
            'class_label': i['class_label'],
            'issue_type': i['issue_type_label'],
            'severity': i['severity'],
            'explanation': i['explanation'],
            'top_coaches': [
                {'name': r['name'], 'weekly_classes': r['weekly_class_count']}
                for r in i['recommendations']
            ],
        }
        for i in analysis['issues'][:25]
    ]

    prompt_data = {
        'gym_name': gym_name,
        'week_range': analysis['week_range'],
        'stats': analysis['stats'],
        'issues': compact_issues,
    }

    parsed, err = _call_openai_json(
        [
            {
                'role': 'system',
                'content': (
                    'You are Spotter AI, an operational scheduling assistant for a gym owner. '
                    'Only reference the exact classes, issues, and coach names provided in the JSON. '
                    'Never invent coaches, classes, or numbers. '
                    'Return JSON with keys: '
                    '"health_summary" (2-3 concise sentences), and '
                    '"prioritized_notes" (object mapping issue_id -> {"plain_explanation": str, "recommended_next_action": str}).'
                ),
            },
            {'role': 'user', 'content': json.dumps(prompt_data)},
        ]
    )

    if parsed is None:
        analysis['ai_status'] = 'unavailable'
        analysis['ai_status_note'] = f'{err} Showing deterministic Spotter rule analysis.'
        analysis['ai_summary'] = None
        return analysis

    analysis['ai_status'] = 'connected'
    analysis['ai_status_note'] = 'AI summary generated from live Spotter schedule data.'
    analysis['ai_summary'] = parsed.get('health_summary') or analysis['deterministic_summary']

    notes = parsed.get('prioritized_notes') or {}
    for issue in analysis['issues']:
        ai_note = notes.get(issue['issue_id'])
        if isinstance(ai_note, dict):
            if ai_note.get('plain_explanation'):
                issue['ai_explanation'] = str(ai_note['plain_explanation'])
            if ai_note.get('recommended_next_action'):
                issue['ai_next_action'] = str(ai_note['recommended_next_action'])

    return analysis


def ask_ai_about_schedule(analysis, question, gym_name):
    """Answer an owner's question strictly from the selected week's structured schedule analysis."""
    prompt_data = {
        'gym_name': gym_name,
        'week_range': analysis['week_range'],
        'stats': analysis['stats'],
        'issues': [
            {
                'class_label': i['class_label'],
                'issue_type': i['issue_type_label'],
                'severity': i['severity'],
                'explanation': i['explanation'],
                'recommended_coaches': [r['name'] for r in i['recommendations']],
            }
            for i in analysis['issues'][:25]
        ],
        'question': question,
    }
    parsed, err = _call_openai_json(
        [
            {
                'role': 'system',
                'content': (
                    'You are Spotter AI. Answer the gym owner question concisely in plain language '
                    'using ONLY the provided JSON schedule analysis. Never invent data. '
                    'Return JSON: {"answer": "..."}.'
                ),
            },
            {'role': 'user', 'content': json.dumps(prompt_data)},
        ]
    )
    if parsed is None or not parsed.get('answer'):
        return False, err or 'AI service is currently unavailable.'
    return True, str(parsed['answer'])


@transaction.atomic
def revalidate_and_assign_coach(gym, actor, class_id, slot_index, coach_id):
    """Revalidate all Spotter scheduling rules server-side before saving an approved assignment."""
    if slot_index not in (0, 1):
        return False, 'Invalid coach slot selected.'

    cls = GymClass.objects.select_for_update().filter(pk=class_id, gym=gym).first()
    if cls is None:
        return False, 'Class not found for this gym.'

    coach = (
        User.objects.filter(
            pk=coach_id,
            gym_memberships__gym=gym,
            gym_memberships__status=GymMembership.STATUS_ACTIVE,
        ).first()
    )
    if coach is None:
        return False, 'Selected coach is no longer an active member of this gym.'

    other_field = 'coach_2' if slot_index == 0 else 'coach_1'
    if getattr(cls, other_field) == coach:
        return False, 'That coach is already assigned to the other position in this class.'

    vac = get_coach_vacation_on_date(gym, coach, cls.date)
    if vac is not None:
        coach_name = coach.first_name or coach.username.capitalize()
        return (
            False,
            f'{coach_name} has scheduled vacation ({vac.start_date:%b %d, %Y} – {vac.end_date:%b %d, %Y}) '
            f'and cannot be assigned on {cls.date:%b %d, %Y}.',
        )

    same_day_classes = list(
        GymClass.objects.filter(gym=gym, date=cls.date)
        .exclude(pk=cls.pk)
        .filter(coach_1=coach)
        | GymClass.objects.filter(gym=gym, date=cls.date).exclude(pk=cls.pk).filter(coach_2=coach)
    )
    for other in same_day_classes:
        if _classes_overlap(cls, other):
            coach_name = coach.first_name or coach.username.capitalize()
            return (
                False,
                f'{coach_name} is now assigned to an overlapping class ({other.time_label}) on {cls.date:%b %d, %Y}.',
            )

    field = 'coach_1' if slot_index == 0 else 'coach_2'
    open_field = 'coach_1_open_to_release' if slot_index == 0 else 'coach_2_open_to_release'
    released_field = 'released_by_1' if slot_index == 0 else 'released_by_2'

    setattr(cls, field, coach)
    setattr(cls, open_field, False)
    setattr(cls, released_field, None)
    cls.save(update_fields=[field, open_field, released_field, 'updated_at'])

    coach_label = coach.first_name or coach.username.capitalize()
    summary = f'Spotter AI Assistant approved: assigned {coach_label} to Coach {slot_index + 1} for {cls}'
    ScheduleAuditLog.objects.create(
        gym=gym,
        actor=actor,
        action=ScheduleAuditLog.ACTION_OVERRIDE,
        summary=summary,
    )
    return True, summary
