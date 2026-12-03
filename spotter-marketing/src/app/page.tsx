import Link from "next/link";
import {
  ArrowRight,
  Building2,
  CalendarCheck2,
  Clock,
  Dumbbell,
  MailCheck,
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
      "Replace ad-hoc spreadsheets and group chats with one reliable coaching schedule.",
    icon: Dumbbell,
  },
  {
    title: "Boutique Fitness Studios",
    description:
      "Keep specialized class formats staffed with the right coaches every day of the week.",
    icon: CalendarCheck2,
  },
  {
    title: "F45-Style Fitness Studios",
    description:
      "Manage multi-coach class slots, high-frequency weekly templates, and weekend hours effortlessly.",
    icon: Clock,
  },
  {
    title: "Multi-Location Businesses",
    description:
      "Support separate gym branding, schedules, and coaching rosters from one platform.",
    icon: Building2,
  },
];

const coreBenefits = [
  {
    title: "End WhatsApp & Spreadsheet Chaos",
    description:
      "Stop chasing coaches across text threads. Every class slot, release, and claim lives in one live schedule.",
    icon: RefreshCw,
  },
  {
    title: "Release Shifts Without Losing Coverage",
    description:
      "Coaches can mark a shift as Open to Release so they stay assigned until an eligible teammate claims it.",
    icon: ShieldCheck,
  },
  {
    title: "Clear Coach & Class Visibility",
    description:
      "Color-coded coach assignments, My Classes, and Available Classes views keep everyone aligned at a glance.",
    icon: Users,
  },
  {
    title: "Automated Notifications & Reminders",
    description:
      "Email alerts notify coaches when shifts open up, get claimed, or need urgent coverage before class.",
    icon: MailCheck,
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
      <section className="relative overflow-hidden border-b border-slate-100 bg-gradient-to-b from-slate-50/90 via-white to-white">
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 sm:pb-24 sm:pt-20 lg:px-8">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 shadow-xs">
              <span className="h-2 w-2 rounded-full bg-brand-accent animate-pulse-subtle" />
              Built for gyms &amp; fitness studio operators
            </div>

            <h1 className="text-4xl font-extrabold tracking-tight text-slate-950 sm:text-6xl">
              {brandConfig.tagline}
            </h1>

            <p className="mt-6 text-lg leading-relaxed text-slate-600 sm:text-xl">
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
      <section className="border-b border-slate-100 bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Who Spotter Is Built For"
            title="Designed for busy coaching teams"
            description="Whether you run a single neighborhood studio or multiple training locations, Spotter keeps your coaching floor covered."
          />

          <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {targetStudios.map((studio) => {
              const Icon = studio.icon;
              return (
                <div
                  key={studio.title}
                  className="rounded-2xl border border-slate-200 bg-slate-50/50 p-6 transition-all duration-150 hover:border-slate-300 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-950">
                    {studio.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {studio.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Main Benefits */}
      <section className="border-b border-slate-100 bg-slate-50/70 py-16 sm:py-24">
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
                  className="flex gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs"
                >
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-accent-soft text-brand-accent">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-lg font-bold text-slate-950">
                      {benefit.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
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
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-primary hover:text-brand-accent transition-colors"
            >
              See all Spotter features
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* How It Works Overview */}
      <section className="border-b border-slate-100 bg-white py-16 sm:py-24">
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
                className="rounded-2xl border border-slate-200 bg-slate-50/40 p-5"
              >
                <span className="inline-block font-mono text-xs font-bold text-brand-accent">
                  STEP {item.step}
                </span>
                <h3 className="mt-2.5 text-base font-bold text-slate-950">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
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
      <section className="bg-brand-primary py-16 text-white sm:py-20">
        <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Ready to simplify your studio&apos;s coaching schedule?
          </h2>
          <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-slate-200 sm:text-lg">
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
