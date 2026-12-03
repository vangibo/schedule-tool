import Link from "next/link";
import {
  ArrowRight,
  Building2,
  CalendarCheck2,
  Dumbbell,
  Palette,
  RefreshCw,
  ShieldCheck,
  Users,
} from "lucide-react";
import { brandConfig } from "@/config/brand";
import { Button } from "@/components/Button";
import { SectionHeading } from "@/components/SectionHeading";
import { ScheduleMockup } from "@/components/ScheduleMockup";

const targetStudios = [
  {
    title: "Independent Gyms",
    description:
      "Replace ad-hoc spreadsheets and group chats with one reliable coaching schedule tailored to your gym.",
    icon: Dumbbell,
  },
  {
    title: "Boutique Fitness Studios",
    description:
      "Keep specialized class formats, high-frequency weekly templates, and weekend hours staffed effortlessly.",
    icon: CalendarCheck2,
  },
  {
    title: "Multi-Location Businesses",
    description:
      "Support separate gym branding, schedules, and coaching rosters across every location from one platform.",
    icon: Building2,
  },
];

const coreBenefits = [
  {
    title: "White-Labelled to Your Gym",
    description:
      "Design a white-labelled scheduling product for your studio—customize the app name, tagline, logo, and brand colors so your team feels at home.",
    icon: Palette,
  },
  {
    title: "No Maximum Number of Coaches",
    description:
      "Add your entire coaching roster with no cap on team size. Approve new coaches, toggle roles, and assign color badges in one place.",
    icon: Users,
  },
  {
    title: "Swap Shifts Without Group Messages",
    description:
      "Coaches release or swap shifts directly in Spotter without messaging the group chat—eligible teammates claim open shifts in one click.",
    icon: RefreshCw,
  },
  {
    title: "Zero-Gap Coverage Protection",
    description:
      "Use Open to Release so coaches remain assigned until covered, keeping the master schedule updated in real time with automated email alerts.",
    icon: ShieldCheck,
  },
];

const workflowSteps = [
  {
    step: "01",
    title: "Build your weekly schedule",
    description:
      "Set up your recurring class templates and assign coaches to each class slot.",
  },
  {
    step: "02",
    title: "Coaches view their classes",
    description:
      "Every coach sees their assigned shifts in My Classes alongside the full gym schedule.",
  },
  {
    step: "03",
    title: "Release shifts when plans change",
    description:
      "Coaches release shifts they cannot work—or flag them Open to Release until covered.",
  },
  {
    step: "04",
    title: "Eligible coaches claim coverage",
    description:
      "Available coaches see open shifts immediately and claim them in one click.",
  },
  {
    step: "05",
    title: "Master schedule stays in sync",
    description:
      "The studio schedule updates in real time for admins and coaches—no manual edits required.",
  },
];

export default function HomePage() {
  return (
    <>
      {/* Hero Section */}
      <section className="border-b border-[#E4EBE7] bg-[#FAFBF9]">
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 sm:pb-24 sm:pt-20 lg:px-8">
          <div className="mx-auto max-w-3xl text-center">
            <h1 className="font-display text-4xl font-extrabold tracking-tight text-[#102F2B] sm:text-6xl">
              {brandConfig.tagline}
            </h1>

            <p className="mt-6 text-lg leading-relaxed text-[#64736F] sm:text-xl">
              {brandConfig.description}
            </p>

            <div className="mt-9 flex flex-col items-center justify-center gap-3.5 sm:flex-row">
              <Button href="/contact" variant="primary" size="lg">
                Book a Demo
                <ArrowRight className="h-4 w-4" />
              </Button>
              <Button href="/features" variant="outline" size="lg">
                Explore Features
              </Button>
            </div>
          </div>

          {/* Interactive Product Preview */}
          <div className="mx-auto mt-14 max-w-5xl">
            <ScheduleMockup />
          </div>
        </div>
      </section>

      {/* Target Fitness Businesses */}
      <section className="border-b border-[#E4EBE7] bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Who Spotter Is Built For"
            title="Designed for busy coaching teams"
            description="Whether you run a single neighborhood studio or multiple training locations, Spotter keeps your coaching floor covered."
          />

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
            {targetStudios.map((studio) => {
              const Icon = studio.icon;
              return (
                <div
                  key={studio.title}
                  className="rounded-2xl border border-[#E4EBE7] bg-[#FAFBF9] p-6 transition-all duration-150 hover:border-[#063F36]/25 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#D7F8E5] text-[#063F36]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 font-display text-base font-bold text-[#102F2B]">
                    {studio.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#64736F]">
                    {studio.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Main Benefits */}
      <section className="border-b border-[#E4EBE7] bg-[#FAFBF9] py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Why Gym Owners Switch"
            title="Less admin time. Zero missed coverage."
            description="Give your coaches a fast, self-serve way to manage shifts while keeping studio admins firmly in control."
          />

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2">
            {coreBenefits.map((benefit) => {
              const Icon = benefit.icon;
              return (
                <div
                  key={benefit.title}
                  className="flex gap-4 rounded-2xl border border-[#E4EBE7] bg-white p-6 shadow-xs"
                >
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#D7F8E5] text-[#063F36]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="font-display text-lg font-bold text-[#102F2B]">
                      {benefit.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#64736F]">
                      {benefit.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-10 text-center">
            <Link
              href="/features"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#063F36] hover:text-[#003B32] transition-colors"
            >
              See all Spotter features
              <ArrowRight className="h-4 w-4 text-[#25D98B]" />
            </Link>
          </div>
        </div>
      </section>

      {/* How It Works Overview */}
      <section className="border-b border-[#E4EBE7] bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="How Spotter Works"
            title="From weekly templates to real-time coverage"
            description="A straightforward workflow your coaches will actually use."
          />

          <div className="mt-12 grid grid-cols-1 gap-5 md:grid-cols-5">
            {workflowSteps.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-[#E4EBE7] bg-[#FAFBF9] p-5"
              >
                <span className="inline-block rounded-md bg-[#D7F8E5] px-2 py-0.5 text-[11px] font-bold text-[#063F36]">
                  STEP {item.step}
                </span>
                <h3 className="mt-3 font-display text-base font-bold text-[#102F2B]">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[#64736F]">
                  {item.description}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-10 text-center">
            <Button href="/how-it-works" variant="outline" size="md">
              Walk Through the Full Workflow
            </Button>
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="bg-[#063F36] py-16 text-white sm:py-20">
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
          <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">
            Ready to simplify your studio&apos;s coaching schedule?
          </h2>
          <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-[#D7F8E5]/90 sm:text-lg">
            See how Spotter helps gym owners and head coaches eliminate manual
            scheduling and keep every class covered.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3.5 sm:flex-row">
            <Button href="/contact" variant="secondary" size="lg">
              Book a Demo
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button
              href="/pricing"
              variant="outline"
              size="lg"
              className="border-white/25 bg-white/10 text-white hover:bg-white/20 hover:border-white/40"
            >
              View Pricing Info
            </Button>
          </div>
        </div>
      </section>
    </>
  );
}
