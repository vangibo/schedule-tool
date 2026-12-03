import type { Metadata } from "next";
import {
  ArrowRight,
  CalendarPlus,
  CheckCircle2,
  HandHelping,
  RefreshCw,
  UserCheck,
} from "lucide-react";
import { Button } from "@/components/Button";
import { SectionHeading } from "@/components/SectionHeading";

export const metadata: Metadata = {
  title: "How It Works",
  description:
    "See how Spotter keeps gym coaching schedules in sync: build class templates, assign coaches, release shifts, claim coverage, and update the master schedule automatically.",
};

const steps = [
  {
    number: "01",
    title: "Gym owners create their class schedules",
    description:
      "Configure your studio's weekly class templates—including weekday, Saturday, and Sunday hours—and set up your coaching roster in the Gym & Class Settings console.",
    icon: CalendarPlus,
    detail:
      "Templates generate your weekly schedule structure automatically so you never rebuild your calendar from scratch.",
  },
  {
    number: "02",
    title: "Coaches are assigned to classes",
    description:
      "Use the Assign Coaches console to assign Coach 1 and Coach 2 slots across the week. Each coach gets a distinct color badge so the schedule is easy to scan.",
    icon: UserCheck,
    detail:
      "Coaches immediately see their upcoming assignments in their My Classes view.",
  },
  {
    number: "03",
    title: "Coaches release shifts they cannot work",
    description:
      "When life happens, coaches don't need to message a group chat. They can release a shift directly in Spotter—or mark it Open to Release so they stay assigned until someone takes it.",
    icon: RefreshCw,
    detail:
      "Open to Release eliminates the risk of an unstaffed class while still giving teammates the option to pick up the shift.",
  },
  {
    number: "04",
    title: "Eligible coaches can claim available shifts",
    description:
      "Open and Open-to-Release shifts appear in the Available Classes feed, and eligible coaches receive email notifications so they can claim coverage in one click.",
    icon: HandHelping,
    detail:
      "If a released shift remains unclaimed close to class time, Spotter triggers a 6-hour safety check so coverage isn't missed.",
  },
  {
    number: "05",
    title: "The master schedule updates for everyone",
    description:
      "As soon as a shift is claimed, the studio's master schedule updates in real time for admins and every coach on the roster.",
    icon: CheckCircle2,
    detail:
      "No manual spreadsheet edits, no conflicting versions, and no wondering who is coaching tomorrow's 5:30 AM class.",
  },
];

export default function HowItWorksPage() {
  return (
    <>
      <section className="border-b border-[#E4EBE7] bg-[#FAFBF9] py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="How Spotter Works"
            title="Five simple steps from schedule creation to covered classes"
            description="Built to save gym owners hours of weekly coordination while giving coaches a clear, self-serve shift workflow."
          />
        </div>
      </section>

      <section className="bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8">
          <div className="space-y-6">
            {steps.map((step) => {
              const Icon = step.icon;
              return (
                <div
                  key={step.number}
                  className="rounded-2xl border border-[#E4EBE7] bg-white p-6 shadow-xs sm:p-8"
                >
                  <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#063F36] text-[#25D98B]">
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <span className="inline-block rounded-md bg-[#D7F8E5] px-2 py-0.5 text-xs font-bold tracking-wider text-[#063F36]">
                        STEP {step.number}
                      </span>
                      <h2 className="mt-2 font-display text-xl font-bold text-[#102F2B]">
                        {step.title}
                      </h2>
                      <p className="mt-2.5 text-base leading-relaxed text-[#64736F]">
                        {step.description}
                      </p>
                      <p className="mt-3 rounded-lg bg-[#FAFBF9] px-3.5 py-2.5 text-sm text-[#102F2B] border border-[#E4EBE7]">
                        {step.detail}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-12 flex flex-col items-center justify-center gap-3.5 sm:flex-row">
            <Button href="/contact" variant="primary" size="lg">
              Book a Demo
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button href="/features" variant="outline" size="lg">
              Explore All Features
            </Button>
          </div>
        </div>
      </section>
    </>
  );
}
