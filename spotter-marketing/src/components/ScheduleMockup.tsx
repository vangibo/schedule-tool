"use client";

import { useState } from "react";
import { Calendar, CheckCircle2, Clock, RefreshCw, Users } from "lucide-react";

type MockupTab = "schedule" | "releases";

interface ShiftCell {
  time: string;
  coach1: string;
  coach1Color: string;
  coach2: string;
  coach2Color: string;
  status: "assigned" | "open-to-release" | "open";
}

const sampleMondayShifts: ShiftCell[] = [
  {
    time: "5:30 AM",
    coach1: "Conor",
    coach1Color: "#D97706",
    coach2: "CJ",
    coach2Color: "#7C3AED",
    status: "assigned",
  },
  {
    time: "6:30 AM",
    coach1: "Eric",
    coach1Color: "#2563EB",
    coach2: "Open to Release",
    coach2Color: "#EA580C",
    status: "open-to-release",
  },
  {
    time: "7:30 AM",
    coach1: "Corne",
    coach1Color: "#16A34A",
    coach2: "Available",
    coach2Color: "#E11D48",
    status: "open",
  },
  {
    time: "12:15 PM",
    coach1: "Roisin",
    coach1Color: "#0D9488",
    coach2: "Jake",
    coach2Color: "#65A30D",
    status: "assigned",
  },
];

export function ScheduleMockup() {
  const [activeTab, setActiveTab] = useState<MockupTab>("schedule");
  const [claimed, setClaimed] = useState(false);

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-xl shadow-slate-900/5">
      {/* Window Chrome */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/80 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="ml-2 text-xs font-medium text-slate-500">
            Spotter &middot; Weekly Studio Schedule
          </span>
        </div>

        <div
          role="tablist"
          aria-label="Preview Spotter views"
          className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs font-medium"
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "schedule"}
            onClick={() => setActiveTab("schedule")}
            className={`rounded-md px-3 py-1 transition-colors cursor-pointer ${
              activeTab === "schedule"
                ? "bg-brand-primary text-white"
                : "text-slate-600 hover:text-slate-950"
            }`}
          >
            Master Schedule
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "releases"}
            onClick={() => setActiveTab("releases")}
            className={`rounded-md px-3 py-1 transition-colors cursor-pointer ${
              activeTab === "releases"
                ? "bg-brand-primary text-white"
                : "text-slate-600 hover:text-slate-950"
            }`}
          >
            Available Shifts
          </button>
        </div>
      </div>

      {/* Interactive Preview Body */}
      <div className="p-4 sm:p-6">
        {activeTab === "schedule" ? (
          <div>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-brand-primary" />
                <span className="text-sm font-semibold text-slate-900">
                  Current Week &middot; Studio Floor
                </span>
              </div>
              <div className="flex items-center gap-3 text-xs text-slate-500">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-emerald-500" />
                  Covered
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-amber-500" />
                  Open to Release
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-rose-500" />
                  Needs Coach
                </span>
              </div>
            </div>

            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200">
              {sampleMondayShifts.map((shift) => {
                const isClaimableOpen = shift.status === "open" && !claimed;
                const displayCoach2 =
                  shift.status === "open" && claimed
                    ? "Vanessa (Claimed)"
                    : shift.coach2;
                const displayColor2 =
                  shift.status === "open" && claimed
                    ? "#059669"
                    : shift.coach2Color;

                return (
                  <div
                    key={shift.time}
                    className="grid grid-cols-1 gap-3 px-4 py-3 sm:grid-cols-12 sm:items-center"
                  >
                    <div className="flex items-center gap-2 sm:col-span-3">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      <span className="text-sm font-semibold text-slate-900">
                        {shift.time}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 sm:col-span-6">
                      <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-800">
                        <span
                          className="h-2 w-2 rounded-sm"
                          style={{ backgroundColor: shift.coach1Color }}
                        />
                        {shift.coach1}
                      </span>

                      <span
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium ${
                          shift.status === "open-to-release"
                            ? "border-amber-200 bg-amber-50 text-amber-900"
                            : isClaimableOpen
                            ? "border-rose-200 bg-rose-50 text-rose-800"
                            : "border-slate-200 bg-slate-50 text-slate-800"
                        }`}
                      >
                        <span
                          className="h-2 w-2 rounded-sm"
                          style={{ backgroundColor: displayColor2 }}
                        />
                        {displayCoach2}
                      </span>
                    </div>

                    <div className="flex sm:col-span-3 sm:justify-end">
                      {shift.status === "open" ? (
                        <button
                          type="button"
                          onClick={() => setClaimed((prev) => !prev)}
                          className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-semibold transition-colors cursor-pointer ${
                            claimed
                              ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                              : "bg-brand-accent text-white hover:bg-brand-accent-hover"
                          }`}
                        >
                          {claimed ? (
                            <>
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Claimed
                            </>
                          ) : (
                            "Claim Shift"
                          )}
                        </button>
                      ) : shift.status === "open-to-release" ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-700">
                          <RefreshCw className="h-3 w-3" />
                          Covered until claimed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          In sync
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Users className="h-4 w-4 text-brand-primary" />
                <span className="text-sm font-semibold text-slate-900">
                  Available Shifts for Eligible Coaches
                </span>
              </div>
              <span className="rounded-full bg-brand-accent-soft px-2.5 py-0.5 text-xs font-semibold text-brand-accent">
                Real-time sync
              </span>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Mon &middot; 6:30 AM
                  </span>
                  <span className="rounded-md bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                    Open to Release
                  </span>
                </div>
                <p className="mt-2 text-sm font-semibold text-slate-900">
                  Coach 2 Position
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  Current coach remains assigned until another coach claims the
                  shift.
                </p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Mon &middot; 7:30 AM
                  </span>
                  <span className="rounded-md bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-800">
                    Open Shift
                  </span>
                </div>
                <p className="mt-2 text-sm font-semibold text-slate-900">
                  Coach 2 Position
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  Claim in one click to update the master schedule for the whole
                  team.
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
