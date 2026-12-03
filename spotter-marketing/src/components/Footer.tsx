import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { brandConfig } from "@/config/brand";
import { SpotterLogo } from "./SpotterLogo";

export function Footer() {
  return (
    <footer className="border-t border-[#E4EBE7] bg-white">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <SpotterLogo showSubtext />
            <p className="mt-4 max-w-md text-sm leading-relaxed text-[#64736F]">
              {brandConfig.description}
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#102F2B]">
              Product
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link
                  href="/features"
                  className="text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  Features
                </Link>
              </li>
              <li>
                <Link
                  href="/how-it-works"
                  className="text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  How It Works
                </Link>
              </li>
              <li>
                <Link
                  href="/pricing"
                  className="text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  Pricing
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#102F2B]">
              Get Started
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link
                  href="/contact"
                  className="text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  Book a Demo
                </Link>
              </li>
              <li>
                <Link
                  href="/contact"
                  className="text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  Contact Us
                </Link>
              </li>
              <li>
                <a
                  href={brandConfig.urls.appLoginUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-[#64736F] transition-colors hover:text-[#063F36]"
                >
                  Customer Login
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-col items-start justify-between gap-4 border-t border-[#E4EBE7] pt-8 sm:flex-row sm:items-center">
          <p className="text-xs text-[#64736F]">
            &copy; 2026 {brandConfig.legalName}. Built for gyms and fitness
            studios.
          </p>
          <p className="text-xs text-[#64736F]">
            {brandConfig.motto} Smarter scheduling for fitness teams.
          </p>
        </div>
      </div>
    </footer>
  );
}
