import type { Metadata } from "next";
import { ArrowRight, CheckCircle2, MessageSquare } from "lucide-react";
import { Button } from "@/components/Button";
import { SectionHeading } from "@/components/SectionHeading";

export const metadata: Metadata = {
  title: "Pricing",
  description:
    "Contact the Spotter team for tailored pricing based on your gym or multi-location fitness studio needs.",
};

const includedItems = [
  "Guided onboarding for your studio's class templates and hours",
  "Design a white-labelled scheduling product (your studio name, tagline, logo, and brand colors)",
  "No maximum number of coaches — invite your entire coaching roster",
  "Coach account approval & role management",
  "Real-time shift release, Open to Release, and shift claiming",
  "Email notifications and automated coverage alerts",
  "Multi-location support when you operate more than one studio",
];

export default function PricingPage() {
  return (
    <>
      <section className="border-b border-slate-100 bg-slate-50/70 py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Pricing"
            title="Contact us for pricing"
            description="Every gym and fitness studio operates differently. Tell us about your coaching team and number of locations, and we'll put together a straightforward plan for your business."
          />
        </div>
      </section>

      <section className="bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-accent-soft text-brand-accent">
                <MessageSquare className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-slate-950">
                  Tailored to your studio &amp; locations
                </h2>
                <p className="text-sm text-slate-600">
                  For independent gyms, boutique studios, F45-style studios, and
                  multi-location groups.
                </p>
              </div>
            </div>

            <div className="mt-8 border-t border-slate-100 pt-6">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                What&apos;s included with Spotter
              </h3>
              <ul className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                {includedItems.map((item) => (
                  <li
                    key={item}
                    className="flex items-start gap-2.5 text-sm text-slate-700"
                  >
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="mt-9 flex flex-col items-center justify-between gap-4 rounded-2xl bg-slate-50 p-6 sm:flex-row">
              <div>
                <p className="text-base font-bold text-slate-950">
                  Want a quote or live walkthrough?
                </p>
                <p className="mt-1 text-sm text-slate-600">
                  Share your gym name and location count and we&apos;ll follow
                  up promptly.
                </p>
              </div>
              <Button href="/contact" variant="primary" size="md">
                Contact Us for Pricing
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
