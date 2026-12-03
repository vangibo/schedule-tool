"use client";

import { useState } from "react";
import {
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Image as ImageIcon,
  RefreshCw,
} from "lucide-react";

type MockupView = "schedule" | "available";

interface SlotCoach {
  name: string;
  color: string;
  open?: boolean;
}

interface TimeRow {
  time: string;
  mon: [SlotCoach, SlotCoach];
  tue: [SlotCoach, SlotCoach];
  wed: [SlotCoach, SlotCoach];
  thu: [SlotCoach, SlotCoach];
  fri: [SlotCoach, SlotCoach];
  satTime: string;
  sat: [SlotCoach, SlotCoach];
  sunTime: string;
  sun: [SlotCoach, SlotCoach];
}

const C = {
  conor: { name: "Conor", color: "#D97706" },
  eric: { name: "Eric", color: "#0284C7" },
  tai: { name: "Tai", color: "#65A30D" },
  julian: { name: "Julian", color: "#B45309" },
  jeff: { name: "Jeff", color: "#0891B2" },
  jake: { name: "Jake", color: "#84CC16" },
  cj: { name: "CJ", color: "#7C3AED" },
  corne: { name: "Corne", color: "#16A34A" },
  open: { name: "-- Open --", color: "#CBD5E1", open: true },
};

const gridRows: TimeRow[] = [
  {
    time: "5:30 AM",
    mon: [C.conor, C.eric],
    tue: [C.eric, C.tai],
    wed: [C.conor, C.open],
    thu: [C.julian, C.eric],
    fri: [C.conor, C.open],
    satTime: "7:30 AM",
    sat: [C.conor, C.cj],
    sunTime: "7:30 AM",
    sun: [C.conor, C.corne],
  },
  {
    time: "6:30 AM",
    mon: [C.eric, C.conor],
    tue: [C.eric, C.tai],
    wed: [C.conor, C.jeff],
    thu: [C.julian, C.jake],
    fri: [C.conor, C.jeff],
    satTime: "8:45 AM",
    sat: [C.conor, C.cj],
    sunTime: "8:30 AM",
    sun: [C.conor, C.corne],
  },
  {
    time: "7:30 AM",
    mon: [C.eric, C.conor],
    tue: [C.eric, C.conor],
    wed: [C.conor, C.jeff],
    thu: [C.julian, C.jake],
    fri: [C.conor, C.jeff],
    satTime: "10:00 AM",
    sat: [C.conor, C.cj],
    sunTime: "9:30 AM",
    sun: [C.conor, C.corne],
  },
];

function CoachPill({
  coach,
  claimed,
  onClaim,
}: {
  coach: SlotCoach;
  claimed?: boolean;
  onClaim?: () => void;
}) {
  if (coach.open && !claimed) {
    return (
      <button
        type="button"
        onClick={onClaim}
        title="Click to claim this open shift"
        className="flex w-full items-center justify-between gap-1 rounded border border-dashed border-amber-400 bg-amber-50/90 px-1.5 py-1 text-[10px] font-semibold text-amber-900 transition-colors hover:bg-amber-100 cursor-pointer"
      >
        <span className="flex items-center gap-1 truncate">
          <span className="h-2 w-2 shrink-0 rounded-[2px] bg-slate-300" />
          -- Open --
        </span>
        <span className="text-[9px] text-amber-700">&#9662;</span>
      </button>
    );
  }

  const displayName = coach.open && claimed ? "Vanessa" : coach.name;
  const displayColor = coach.open && claimed ? "#059669" : coach.color;

  return (
    <div
      className={`flex w-full items-center justify-between gap-1 rounded border px-1.5 py-1 text-[10px] font-medium text-slate-800 bg-white ${
        coach.open && claimed
          ? "border-emerald-400 bg-emerald-50/60"
          : "border-slate-200"
      }`}
    >
      <span className="flex items-center gap-1 truncate">
        <span
          className="h-2 w-2 shrink-0 rounded-[2px]"
          style={{ backgroundColor: displayColor }}
        />
        {displayName}
      </span>
      <span className="text-[9px] text-slate-400">&#9662;</span>
    </div>
  );
}

export function ScheduleMockup() {
  const [view, setView] = useState<MockupView>("schedule");
  const [claimedWed, setClaimedWed] = useState(false);
  const [claimedFri, setClaimedFri] = useState(false);

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-xl shadow-slate-900/5">
      {/* Top Preview Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-4 py-2.5 sm:px-5">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="ml-2 text-xs font-medium text-slate-500">
            White-Labelled Gym Portal Preview &middot; Click any{" "}
            <span className="font-semibold text-amber-700">-- Open --</span>{" "}
            slot to test claiming
          </span>
        </div>

        <div
          role="tablist"
          aria-label="Preview app views"
          className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs font-medium"
        >
          <button
            type="button"
            role="tab"
            aria-selected={view === "schedule"}
            onClick={() => setView("schedule")}
            className={`rounded-md px-3 py-1 transition-colors cursor-pointer ${
              view === "schedule"
                ? "bg-[#132356] text-white"
                : "text-slate-600 hover:text-slate-950"
            }`}
          >
            Build Schedule
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={view === "available"}
            onClick={() => setView("available")}
            className={`rounded-md px-3 py-1 transition-colors cursor-pointer ${
              view === "available"
                ? "bg-[#132356] text-white"
                : "text-slate-600 hover:text-slate-950"
            }`}
          >
            Coach Shift Swaps
          </button>
        </div>
      </div>

      {/* App Shell Matching Live Gym Owner App */}
      <div className="grid grid-cols-1 lg:grid-cols-12 bg-gradient-to-br from-slate-50 via-white to-rose-50/40">
        {/* Left Sidebar */}
        <aside className="hidden border-r border-slate-200/80 bg-white/95 p-4 lg:col-span-3 lg:flex lg:flex-col lg:justify-between">
          <div>
            {/* White-Labelled Gym Header */}
            <div className="flex items-center gap-2.5 pb-5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#132356] text-[11px] font-extrabold text-white">
                O&amp;B
              </div>
              <div className="leading-tight">
                <div className="text-xs font-extrabold tracking-tight text-[#132356]">
                  O&amp;B SCHEDULER
                </div>
                <div className="text-[10px] font-semibold tracking-wider text-rose-600">
                  YOUR GYM BRANDING
                </div>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center gap-2 rounded-xl bg-[#132356] px-3 py-2 text-xs font-semibold text-white shadow-xs">
                <Calendar className="h-3.5 w-3.5" />
                Build Schedule
              </div>
              <div className="flex items-center justify-between rounded-xl px-3 py-2 text-xs font-medium text-slate-700">
                <span className="flex items-center gap-2">
                  <Clock className="h-3.5 w-3.5 text-slate-400" />
                  My Classes
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-[#132356]">
                  33
                </span>
              </div>
              <div className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-slate-700">
                <RefreshCw className="h-3.5 w-3.5 text-slate-400" />
                Past Schedules
              </div>
            </div>

            <div className="mt-6">
              <div className="px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                Gym Admin
              </div>
              <div className="mt-2 space-y-1.5">
                <div className="rounded-full border border-slate-200 bg-slate-100/80 px-3 py-1.5 text-center text-[11px] font-semibold text-[#132356]">
                  Assign Coaches
                </div>
                <div className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-center text-[11px] font-semibold text-[#132356]">
                  Manage Coaches
                </div>
                <div className="rounded-full bg-[#C8102E] px-3 py-1.5 text-center text-[11px] font-semibold text-white">
                  Gym &amp; Class Settings
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600">
            <span className="font-semibold text-slate-900">White-labelled</span>{" "}
            with your studio&apos;s own name, logo, and colors.
          </div>
        </aside>

        {/* Main Workspace */}
        <div className="p-4 sm:p-5 lg:col-span-9">
          {/* Top User Bar */}
          <div className="mb-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 lg:hidden">
              <span className="rounded-md bg-[#132356] px-2 py-1 text-[10px] font-extrabold text-white">
                O&amp;B
              </span>
              <span className="text-xs font-bold text-[#132356]">
                O&amp;B SCHEDULER
              </span>
            </div>
            <div className="ml-auto flex items-center gap-2">
              <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-2.5 py-1">
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-sky-600 text-[9px] font-bold text-white">
                  ER
                </span>
                <span className="text-[11px] font-semibold text-slate-800">
                  Eric{" "}
                  <span className="font-normal text-slate-400">GYM ADMIN</span>
                </span>
              </div>
              <span className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700">
                Sign Out
              </span>
            </div>
          </div>

          {view === "schedule" ? (
            <>
              {/* 4 Week Selector Pills */}
              <div className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
                <div className="rounded-xl bg-[#132356] px-3 py-2 text-white shadow-xs">
                  <div className="text-[10px] font-bold uppercase tracking-wide">
                    Week 1 (This Week)
                  </div>
                  <div className="text-[10px] text-slate-300">
                    Nov 30 &ndash; Dec 6
                  </div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white px-3 py-2">
                  <div className="text-[10px] font-bold uppercase tracking-wide text-[#132356]">
                    Week 2
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Dec 7 &ndash; Dec 13
                  </div>
                </div>
                <div className="hidden rounded-xl border border-slate-200 bg-white px-3 py-2 sm:block">
                  <div className="text-[10px] font-bold uppercase tracking-wide text-[#132356]">
                    Week 3
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Dec 14 &ndash; Dec 20
                  </div>
                </div>
                <div className="hidden rounded-xl border border-slate-200 bg-white px-3 py-2 sm:block">
                  <div className="text-[10px] font-bold uppercase tracking-wide text-[#132356]">
                    Week 4
                  </div>
                  <div className="text-[10px] text-slate-500">
                    Dec 21 &ndash; Dec 27
                  </div>
                </div>
              </div>

              {/* Action Row */}
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-extrabold tracking-tight text-[#132356]">
                    CURRENT SCHEDULE
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Monitor coach assignments and coverage gaps in real time.
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] font-medium text-slate-700">
                    All Statuses &#9662;
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-3 py-1 text-[11px] font-semibold text-white">
                    <Check className="h-3 w-3" />
                    Save Changes
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-[#C8102E] px-3 py-1 text-[11px] font-semibold text-white">
                    <ImageIcon className="h-3 w-3" />
                    Export as Image
                  </span>
                </div>
              </div>

              {/* Schedule Grid Table */}
              <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-xs">
                <table className="w-full min-w-[760px] border-collapse text-left">
                  <thead>
                    <tr className="bg-[#132356] text-[10px] font-bold uppercase tracking-wider text-white">
                      <th className="px-2.5 py-2.5">Time</th>
                      <th className="px-2 py-2.5">Mon 30</th>
                      <th className="px-2 py-2.5">Tues 1</th>
                      <th className="px-2 py-2.5">Weds 2</th>
                      <th className="px-2 py-2.5">Thurs 3</th>
                      <th className="px-2 py-2.5">Fri 4</th>
                      <th className="px-2 py-2.5 text-center">Sat Hours</th>
                      <th className="px-2 py-2.5">Sat 5</th>
                      <th className="px-2 py-2.5 text-center">Sun Hours</th>
                      <th className="px-2 py-2.5">Sun 6</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {gridRows.map((row) => (
                      <tr key={row.time} className="align-middle">
                        <td className="px-2.5 py-2 text-[11px] font-bold text-[#132356] whitespace-nowrap">
                          {row.time}
                        </td>
                        <td className="p-1.5">
                          <div className="space-y-1 rounded-lg border border-emerald-200/80 bg-emerald-50/30 p-1">
                            <CoachPill coach={row.mon[0]} />
                            <CoachPill coach={row.mon[1]} />
                          </div>
                        </td>
                        <td className="p-1.5">
                          <div className="space-y-1 rounded-lg border border-emerald-200/80 bg-emerald-50/30 p-1">
                            <CoachPill coach={row.tue[0]} />
                            <CoachPill coach={row.tue[1]} />
                          </div>
                        </td>
                        <td className="p-1.5">
                          <div
                            className={`space-y-1 rounded-lg border p-1 ${
                              row.wed[1].open && !claimedWed
                                ? "border-amber-200 bg-amber-50/40"
                                : "border-emerald-200/80 bg-emerald-50/30"
                            }`}
                          >
                            <CoachPill coach={row.wed[0]} />
                            <CoachPill
                              coach={row.wed[1]}
                              claimed={row.wed[1].open ? claimedWed : false}
                              onClaim={
                                row.wed[1].open
                                  ? () => setClaimedWed((prev) => !prev)
                                  : undefined
                              }
                            />
                          </div>
                        </td>
                        <td className="p-1.5">
                          <div className="space-y-1 rounded-lg border border-emerald-200/80 bg-emerald-50/30 p-1">
                            <CoachPill coach={row.thu[0]} />
                            <CoachPill coach={row.thu[1]} />
                          </div>
                        </td>
                        <td className="p-1.5">
                          <div
                            className={`space-y-1 rounded-lg border p-1 ${
                              row.fri[1].open && !claimedFri
                                ? "border-amber-200 bg-amber-50/40"
                                : "border-emerald-200/80 bg-emerald-50/30"
                            }`}
                          >
                            <CoachPill coach={row.fri[0]} />
                            <CoachPill
                              coach={row.fri[1]}
                              claimed={row.fri[1].open ? claimedFri : false}
                              onClaim={
                                row.fri[1].open
                                  ? () => setClaimedFri((prev) => !prev)
                                  : undefined
                              }
                            />
                          </div>
                        </td>
                        <td className="px-2 py-2 text-center text-[11px] font-bold text-[#132356] whitespace-nowrap">
                          {row.satTime}
                        </td>
                        <td className="p-1.5">
                          <div className="space-y-1 rounded-lg border border-emerald-200/80 bg-emerald-50/30 p-1">
                            <CoachPill coach={row.sat[0]} />
                            <CoachPill coach={row.sat[1]} />
                          </div>
                        </td>
                        <td className="px-2 py-2 text-center text-[11px] font-bold text-[#132356] whitespace-nowrap">
                          {row.sunTime}
                        </td>
                        <td className="p-1.5">
                          <div className="space-y-1 rounded-lg border border-emerald-200/80 bg-emerald-50/30 p-1">
                            <CoachPill coach={row.sun[0]} />
                            <CoachPill coach={row.sun[1]} />
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          ) : (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-[#132356]">
                    Swap &amp; Release Shifts Without Group Chats
                  </h3>
                  <p className="text-xs text-slate-600">
                    Coaches release shifts directly in the app and eligible
                    teammates claim them in one click.
                  </p>
                </div>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                  Zero WhatsApp threads
                </span>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-[#132356]">
                      Weds 2 &middot; 5:30 AM
                    </span>
                    <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                      Open to Release
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    The assigned coach stays on the schedule until another
                    eligible coach claims the shift—preventing unstaffed
                    classes.
                  </p>
                </div>

                <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-[#132356]">
                      Fri 4 &middot; 5:30 AM
                    </span>
                    <span className="inline-flex items-center gap-1 rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">
                      <CheckCircle2 className="h-3 w-3" />
                      Instant Sync
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    Once claimed, the master schedule updates immediately for
                    gym admins and every coach on the roster.
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
