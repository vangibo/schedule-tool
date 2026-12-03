import type { Metadata } from "next";
import {
  ArrowRight,
  Bell,
  Building2,
  CalendarDays,
  CheckCircle2,
  Eye,
  Palette,
  RefreshCw,
  SlidersHorizontal,
  Users,
} from "lucide-react";
import { Button } from "@/components/Button";
import { SectionHeading } from "@/components/SectionHeading";

export const metadata: Metadata = {
  title: "Features",
  description:
    "Explore Spotter's coaching schedule features: live studio schedules, shift release and claiming, coach approvals, notifications, gym branding, and multi-location support.",
};

const features = [
  {
    title: "Live Coaching Schedules",
    description:
      "View and manage your studio's weekly coaching grid in real time. Support weekday and weekend class hours, multi-week lookahead, and instant PNG schedule exports.",
    icon: CalendarDays,
    highlights: [
      "Color-coded coach assignments across every time slot",
      "Distinct weekday, Saturday, and Sunday class hours",
      "One-click schedule image export for sharing",
    ],
  },
  {
    title: "Shift Release & Claiming",
    description:
      "When a coach can't make a class, they can release the shift or mark it Open to Release—keeping them assigned until another eligible coach claims it.",
    icon: RefreshCw,
    highlights: [
      "Open to Release protects class coverage until claimed",
      "Instant one-click shift claiming by eligible coaches",
      "Master schedule updates automatically for the whole team",
    ],
  },
  {
    title: "Coach Management & Approvals",
    description:
      "Add your entire coaching team with no maximum number of coaches. Coaches create their own account for admin approval, with role toggles and custom color badges.",
    icon: Users,
    highlights: [
      "No maximum number of coaches on your studio roster",
      "Pending coach approval workflow for studio admins",
      "Custom color badges per coach for fast visual scanning",
    ],
  },
  {
    title: "Class Assignments & Weekly Templates",
    description:
      "Set up your recurring weekly class structure once and assign coaches across the week in seconds from the Assign Coaches console.",
    icon: SlidersHorizontal,
    highlights: [
      "Reusable weekly class templates",
      "Bulk coach assignment across days and time slots",
      "Quick adjustments whenever coaching availability changes",
    ],
  },
  {
    title: "Dedicated Schedule Visibility",
    description:
      "Every team member sees the exact view they need—from personal upcoming classes to open shifts ready to claim and 4-week schedule history.",
    icon: Eye,
    highlights: [
      "My Classes view for each coach's assigned shifts",
      "Available Classes feed for open and releasable shifts",
      "Past Schedules archive for reviewing prior weeks",
    ],
  },
  {
    title: "Automated Notifications",
    description:
      "Keep coaches and studio admins informed via email when shifts are released, claimed, or still need coverage before class starts.",
    icon: Bell,
    highlights: [
      "Email alerts for shift releases and claims",
      "6-hour pre-class safety check for unclaimed releases",
      "New coach registration notifications for admins",
    ],
  },
  {
    title: "White-Labelled Studio Branding",
    description:
      "Design a white-labelled scheduling product tailored to your gym. Configure your studio name, tagline, logo, and primary/accent brand colors.",
    icon: Palette,
    highlights: [
      "Custom gym display name and header tagline",
      "Upload your studio logo and set your brand colors",
      "Deliver a white-labelled scheduling portal to your coaches",
    ],
  },
  {
    title: "Multi-Location Support",
    description:
      "Built on a multi-gym architecture so operators with multiple studios can keep each location's schedule, coaches, and branding cleanly separated.",
    icon: Building2,
    highlights: [
      "Isolated schedules and rosters per gym location",
      "Per-location branding and class templates",
      "Structured to scale as you open new studios",
    ],
  },
];

export default function FeaturesPage() {
  return (
    <>
      <section className="border-b border-[#E4EBE7] bg-[#FAFBF9] py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Platform Features"
            title="Everything your coaching team needs to stay covered"
            description="Spotter replaces messy group chats and static spreadsheets with purpose-built tools for gym owners, studio managers, and coaches."
          />
          <div className="mt-8 flex justify-center gap-3.5">
            <Button href="/contact" variant="primary" size="md">
              Book a Demo
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button href="/how-it-works" variant="outline" size="md">
              See How It Works
            </Button>
          </div>
        </div>
      </section>

      <section className="bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-2">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className="flex flex-col rounded-2xl border border-[#E4EBE7] bg-white p-7 shadow-xs transition-shadow hover:shadow-md"
                >
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#D7F8E5] text-[#063F36]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="mt-5 font-display text-xl font-bold text-[#102F2B]">
                    {feature.title}
                  </h2>
                  <p className="mt-2.5 text-sm leading-relaxed text-[#64736F]">
                    {feature.description}
                  </p>
                  <ul className="mt-5 space-y-2 border-t border-[#E4EBE7] pt-4">
                    {feature.highlights.map((item) => (
                      <li
                        key={item}
                        className="flex items-start gap-2 text-sm text-[#102F2B]"
                      >
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#25D98B]" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="border-t border-[#E4EBE7] bg-[#063F36] py-16 text-white">
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
          <h2 className="font-display text-3xl font-bold tracking-tight">
            Want to see these features with your own studio schedule?
          </h2>
          <p className="mt-3 text-base text-[#D7F8E5]/90">
            Book a short walkthrough and we&apos;ll show you how Spotter fits
            your class templates and coaching workflow.
          </p>
          <div className="mt-7">
            <Button href="/contact" variant="secondary" size="lg">
              Book a Demo
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </section>
    </>
  );
}
