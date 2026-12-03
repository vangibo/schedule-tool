import type { Metadata } from "next";
import { CalendarCheck2, Clock, Mail } from "lucide-react";
import { ContactForm } from "@/components/ContactForm";
import { SectionHeading } from "@/components/SectionHeading";

export const metadata: Metadata = {
  title: "Contact & Book a Demo",
  description:
    "Book a Spotter demo or contact our team for pricing and onboarding details for your gym or fitness studio.",
};

export default function ContactPage() {
  return (
    <>
      <section className="border-b border-slate-100 bg-slate-50/70 py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading
            eyebrow="Contact & Demo"
            title="Book a Spotter walkthrough"
            description="Tell us a bit about your gym or fitness studio and we'll follow up to schedule a live demo and discuss pricing."
          />
        </div>
      </section>

      <section className="bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <h2 className="text-2xl font-bold tracking-tight text-slate-950">
                What to expect on your demo
              </h2>
              <p className="mt-3 text-base leading-relaxed text-slate-600">
                We&apos;ll walk through how Spotter handles your studio&apos;s
                weekly class templates, coach approvals, and shift coverage
                workflow.
              </p>

              <div className="mt-8 space-y-5">
                <div className="flex gap-3.5">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary">
                    <CalendarCheck2 className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-950">
                      Tailored to your class schedule
                    </h3>
                    <p className="mt-1 text-sm text-slate-600">
                      See how weekday and weekend class hours, multi-coach
                      slots, and shift releases work for your format.
                    </p>
                  </div>
                </div>

                <div className="flex gap-3.5">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary">
                    <Clock className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-950">
                      Fast studio onboarding
                    </h3>
                    <p className="mt-1 text-sm text-slate-600">
                      Learn how quickly you can configure your gym branding and
                      invite coaches onto one shared schedule.
                    </p>
                  </div>
                </div>

                <div className="flex gap-3.5">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary">
                    <Mail className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-950">
                      Clear pricing conversation
                    </h3>
                    <p className="mt-1 text-sm text-slate-600">
                      Get straightforward pricing based on your studio size and
                      number of locations.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div className="lg:col-span-7">
              <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
                <ContactForm />
              </div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
