"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, ArrowUpRight } from "lucide-react";
import { brandConfig } from "@/config/brand";
import { SpotterLogo } from "./SpotterLogo";
import { Button } from "./Button";

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 w-full border-b border-[#E4EBE7] bg-[#FAFBF9]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <SpotterLogo />

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-1 md:flex"
        >
          {brandConfig.navItems.map((item) => {
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#D7F8E5] text-[#063F36] font-semibold"
                    : "text-[#64736F] hover:bg-[#D7F8E5]/45 hover:text-[#102F2B]"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <a
            href={brandConfig.urls.appLoginUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E4EBE7] bg-white px-3.5 py-2 text-sm font-semibold text-[#063F36] transition-colors hover:bg-[#D7F8E5]/50 hover:border-[#063F36]/25"
          >
            Login
            <ArrowUpRight className="h-3.5 w-3.5 text-[#063F36]" />
          </a>
        </div>

        <button
          type="button"
          className="inline-flex items-center justify-center rounded-lg p-2 text-[#102F2B] hover:bg-[#D7F8E5]/50 md:hidden focus:outline-none focus-visible:ring-2 focus-visible:ring-[#25D98B]"
          aria-expanded={mobileOpen}
          aria-controls="mobile-navigation"
          aria-label={mobileOpen ? "Close menu" : "Open menu"}
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? (
            <X className="h-5 w-5" />
          ) : (
            <Menu className="h-5 w-5" />
          )}
        </button>
      </div>

      {mobileOpen && (
        <div
          id="mobile-navigation"
          className="border-t border-[#E4EBE7] bg-[#FAFBF9] px-4 pb-6 pt-3 md:hidden"
        >
          <nav aria-label="Mobile navigation" className="flex flex-col gap-1">
            {brandConfig.navItems.map((item) => {
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`rounded-lg px-3 py-2.5 text-base font-medium transition-colors ${
                    isActive
                      ? "bg-[#D7F8E5] text-[#063F36] font-semibold"
                      : "text-[#102F2B] hover:bg-[#D7F8E5]/40"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="mt-4 flex flex-col gap-2.5 border-t border-[#E4EBE7] pt-4">
            <a
              href={brandConfig.urls.appLoginUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-[#E4EBE7] bg-white px-4 py-2.5 text-sm font-semibold text-[#063F36] hover:bg-[#D7F8E5]/40"
            >
              Login to Spotter
              <ArrowUpRight className="h-4 w-4 text-[#063F36]" />
            </a>
            <Button
              href="/contact"
              variant="primary"
              size="md"
              className="w-full"
            >
              Book a Demo
            </Button>
          </div>
        </div>
      )}
    </header>
  );
}
