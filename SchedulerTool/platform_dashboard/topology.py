import os
import platform
import socket
import time

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone

from gyms.models import Gym, GymMembership
from schedule.models import GymClass

TOPOLOGY_CACHE_KEY = 'spotter_platform_network_topology_v1'
APP_VERSION = 'v2.4.0'


def _check_db_health():
    start = time.monotonic()
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        latency = round((time.monotonic() - start) * 1000, 1)
        return True, latency
    except Exception:
        return False, None


def build_network_topology():
    """Assemble live NetworkTopologyResponse from Spotter's database, gyms, and service config."""
    now = timezone.now()
    db_ok, db_latency_ms = _check_db_health()
    hostname = socket.gethostname() or 'spotter-control-plane'
    is_railway = bool(os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PROJECT_ID'))
    provider = 'Railway Cloud' if is_railway else 'Local Workstation'

    gyms = list(
        Gym.objects.select_related('subscription', 'branding', 'configuration')
        .prefetch_related('memberships__user')
        .order_by('name')
    )

    instances = []
    nodes = []
    region_counts = {}
    total_classes_count = 0

    for gym in gyms:
        memberships = list(gym.memberships.all())
        active_members = [m for m in memberships if m.status == GymMembership.STATUS_ACTIVE]
        gym_classes_count = GymClass.objects.filter(gym=gym).count()
        total_classes_count += gym_classes_count

        region_name = ', '.join(p for p in (gym.city, gym.province_state) if p) or 'Unassigned'
        region_counts[region_name] = region_counts.get(region_name, 0) + len(active_members)

        instances.append(
            {
                'id': f'gym-{gym.slug}',
                'name': gym.name,
                'hostname': f'/g/{gym.slug}/',
                'url': f'/g/{gym.slug}/',
                'public_url': f'https://schedule-tool-production-a6ac197a.up.railway.app/g/{gym.slug}/',
                'mode': gym.subscription.plan if hasattr(gym, 'subscription') else 'pilot',
                'reachable': gym.status == Gym.STATUS_ACTIVE,
                'node_count': len(memberships),
                'online_nodes': len(active_members),
                'device_count': gym_classes_count,
                'online_devices': gym_classes_count,
            }
        )

        admin_m = next((m for m in memberships if m.role == GymMembership.ROLE_ADMIN), None)
        owner_name = admin_m.display_name if admin_m else gym.name
        owner_email = (admin_m.user.email if admin_m and admin_m.user.email else gym.contact_email) or 'N/A'

        for m in memberships:
            is_active = m.status == GymMembership.STATUS_ACTIVE
            is_admin = m.role == GymMembership.ROLE_ADMIN
            nodes.append(
                {
                    'id': f'node-{gym.slug}-{m.user.username}',
                    'instance_id': f'gym-{gym.slug}',
                    'instance_name': gym.name,
                    'hostname': f'{m.user.username}.{gym.slug}',
                    'active': is_active,
                    'version': APP_VERSION,
                    'latest_version': APP_VERSION,
                    'update_available': False,
                    'os': 'Web / Mobile',
                    'arch': 'Admin' if is_admin else 'Coach',
                    'owner_name': m.display_name,
                    'owner_email': m.user.email or owner_email,
                    'geo_location': region_name,
                    'remote_ip': f'gym-{gym.id}',
                    'lan_ip': f'user-{m.user_id}',
                    'live_count': GymClass.objects.filter(gym=gym, coach_1=m.user).count()
                    + GymClass.objects.filter(gym=gym, coach_2=m.user).count(),
                    'arp_count': 1 if is_active else 0,
                    'rtt_ms': db_latency_ms if is_active else None,
                    'cpu_pct': None,
                    'mem_mb': None,
                    'uptime': 'Active' if is_active else m.get_status_display(),
                }
            )

    online_nodes = sum(1 for n in nodes if n['active'])
    reachable_instances = sum(1 for i in instances if i['reachable'])

    projects = [
        {
            'id': 'proj-spotter-app',
            'name': 'Spotter Booking App',
            'description': 'Multi-tenant Django scheduling & shift-management platform',
            'project_type': 'app',
            'environment': 'production' if not settings.DEBUG else 'development',
            'site_url': 'https://schedule-tool-production-a6ac197a.up.railway.app',
            'active_url': 'https://schedule-tool-production-a6ac197a.up.railway.app',
            'hostname': 'schedule-tool-production-a6ac197a.up.railway.app',
            'color': '#38bdf8',
            'reachable': db_ok,
            'status_label': 'Online' if db_ok else 'Degraded',
            'status_code': 200 if db_ok else 503,
            'latency_ms': db_latency_ms,
            'edge_proxied': True,
            'tls_valid': True,
            'tls_days_remaining': 90,
            'instance_ids': [i['id'] for i in instances],
            'instance_count': len(instances),
            'reachable_instances': reachable_instances,
            'node_count': len(nodes),
            'online_nodes': online_nodes,
            'device_count': total_classes_count,
            'online_devices': total_classes_count,
        },
        {
            'id': 'proj-spotter-marketing',
            'name': 'Spotter Marketing Site',
            'description': 'Public Next.js SaaS website',
            'project_type': 'website',
            'environment': 'production',
            'site_url': 'https://harmonious-determination-production.up.railway.app',
            'active_url': 'https://harmonious-determination-production.up.railway.app',
            'hostname': 'harmonious-determination-production.up.railway.app',
            'color': '#818cf8',
            'reachable': True,
            'status_label': 'Configured',
            'status_code': 200,
            'latency_ms': None,
            'edge_proxied': True,
            'tls_valid': True,
            'tls_days_remaining': 90,
            'instance_ids': [],
            'instance_count': 0,
            'reachable_instances': 0,
            'node_count': 0,
            'online_nodes': 0,
            'device_count': 0,
            'online_devices': 0,
        },
    ]

    db_engine = settings.DATABASES['default']['ENGINE'].split('.')[-1]
    twilio_ok = bool(getattr(settings, 'TWILIO_ACCOUNT_SID', '') and getattr(settings, 'TWILIO_AUTH_TOKEN', ''))
    resend_ok = bool(getattr(settings, 'RESEND_API_KEY', ''))
    ai_ok = bool(getattr(settings, 'ENABLE_SPOTTER_AI', False) and getattr(settings, 'OPENAI_API_KEY', ''))

    services = [
        {
            'unit': 'railway-edge.proxy',
            'role': 'Public TLS & Edge Proxy',
            'status': 'active',
            'active': True,
            'ports': [443, 80],
        },
        {
            'unit': 'gunicorn-django.service',
            'role': 'Spotter Web Application',
            'status': 'active',
            'active': True,
            'ports': [8000],
        },
        {
            'unit': f'{db_engine}.service',
            'role': 'Primary Database',
            'status': 'active' if db_ok else 'failed',
            'active': db_ok,
            'ports': [5432 if db_engine == 'postgresql' else 0],
        },
        {
            'unit': 'twilio-sms.integration',
            'role': 'SMS Alerts & Coach Invites',
            'status': 'active' if twilio_ok else 'standby',
            'active': twilio_ok,
            'ports': [443],
        },
        {
            'unit': 'resend-mail.integration',
            'role': 'Transactional Email',
            'status': 'active' if resend_ok else 'standby',
            'active': resend_ok,
            'ports': [443],
        },
        {
            'unit': 'spotter-ai.assistant',
            'role': 'Schedule AI (Feature-Flagged)',
            'status': 'active' if ai_ok else 'standby',
            'active': ai_ok,
            'ports': [443],
        },
    ]

    domains = [
        {
            'fqdn': 'schedule-tool-production-a6ac197a.up.railway.app',
            'label': 'Spotter App',
            'type': 'CNAME',
            'target': 'railway-edge.proxy',
            'proxied': True,
            'public_url': 'https://schedule-tool-production-a6ac197a.up.railway.app',
            'service_role': 'Django Booking Platform',
            'local_port': 8000,
        },
        {
            'fqdn': 'harmonious-determination-production.up.railway.app',
            'label': 'Marketing Site',
            'type': 'CNAME',
            'target': 'railway-edge.proxy',
            'proxied': True,
            'public_url': 'https://harmonious-determination-production.up.railway.app',
            'service_role': 'Next.js Public Website',
            'local_port': 3000,
        },
        {
            'fqdn': 'schedule-tool-production-a6ac197a.up.railway.app/platform/',
            'label': 'Platform Console',
            'type': 'ROUTE',
            'target': 'gunicorn-django.service',
            'proxied': True,
            'public_url': 'https://schedule-tool-production-a6ac197a.up.railway.app/platform/',
            'service_role': 'Super-Admin Console',
            'local_port': 8000,
        },
    ]
    for gym in gyms:
        domains.append(
            {
                'fqdn': f'schedule-tool-production-a6ac197a.up.railway.app/g/{gym.slug}/',
                'label': gym.name,
                'type': 'ROUTE',
                'target': 'gunicorn-django.service',
                'proxied': False,
                'public_url': f'https://schedule-tool-production-a6ac197a.up.railway.app/g/{gym.slug}/',
                'service_role': f'{gym.name} Workspace',
                'local_port': 8000,
            }
        )

    regions = [{'name': k, 'count': v} for k, v in sorted(region_counts.items())]

    return {
        'scanned_at': now.isoformat(),
        'host': {
            'hostname': hostname,
            'provider': f'{provider} ({platform.system()})',
            'public_ips': ['railway-edge'] if is_railway else ['127.0.0.1'],
            'vpc_ips': [db_engine],
            'local_ips': ['127.0.0.1'],
            'listening_ports': [
                {'proto': 'tcp', 'port': 8000, 'process': 'gunicorn'},
                {'proto': 'tcp', 'port': 5432 if db_engine == 'postgresql' else 0, 'process': db_engine},
            ],
            'services': services,
        },
        'projects': projects,
        'instances': instances,
        'nodes': nodes,
        'domains': domains,
        'regions': regions,
        'summary': {
            'project_count': len(projects),
            'instance_count': len(instances),
            'node_count': len(nodes),
            'online_nodes': online_nodes,
            'remote_devices': total_classes_count,
            'domain_count': len(domains),
        },
    }


def get_cached_topology(force_scan=False):
    if not force_scan:
        cached = cache.get(TOPOLOGY_CACHE_KEY)
        if cached is not None:
            return cached
    data = build_network_topology()
    cache.set(TOPOLOGY_CACHE_KEY, data, timeout=300)
    return data
