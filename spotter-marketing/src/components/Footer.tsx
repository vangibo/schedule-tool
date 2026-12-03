import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { brandConfig } from "@/config/brand";
import { SpotterLogo } from "./SpotterLogo";

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-slate-50">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <SpotterLogo showSubtext />
            <p className="mt-4 max-w-md text-sm leading-relaxed text-slate-600">
              {brandConfig.description}
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Product
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link
                  href="/features"
                  className="text-slate-600 transition-colors hover:text-slate-950"
                >
                  Features
                </Link>
              </li>
              <li>
                <Link
                  href="/how-it-works"
                  className="text-slate-600 transition-colors hover:text-slate-950"
                >
                  How It Works
                </Link>
              </li>
              <li>
                <Link
                  href="/pricing"
                  className="text-slate-600 transition-colors hover:text-slate-950"
                >
                  Pricing
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Get Started
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link
                  href="/contact"
                  className="text-slate-600 transition-colors hover:text-slate-950"
                >
                  Book a Demo
                </Link>
              </li>
              <li>
                <Link
                  href="/contact"
                  className="text-slate-600 transition-colors hover:text-slate-950"
                >
                  Contact Us
                </Link>
              </li>
              <li>
                <a
                  href={brandConfig.urls.appLoginUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-slate-600 transition-colors hover:text-slate-950"
                >
                  Customer Login
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-col items-start justify-between gap-4 border-t border-slate-200 pt-8 sm:flex-row sm:items-center">
          <p className="text-xs text-slate-500">
            &copy; 2026 {brandConfig.legalName}. Built for gyms and fitness
            studios.
          </p>
          <p className="text-xs text-slate-500">
            Coach scheduling &amp; shift coverage, simplified.
          </p>
        </div>
      </div>
    </footer>
  );
}
