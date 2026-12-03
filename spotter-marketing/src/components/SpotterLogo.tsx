import Link from "next/link";
import { brandConfig } from "@/config/brand";

interface SpotterLogoProps {
  showSubtext?: boolean;
  inverted?: boolean;
}

export function SpotterLogo({
  showSubtext = false,
  inverted = false,
}: SpotterLogoProps) {
  return (
    <Link
      href="/"
      className="inline-flex items-center gap-2.5 group focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-accent rounded-lg"
      aria-label={`${brandConfig.name} home`}
    >
      {brandConfig.logo.imageUrl ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={brandConfig.logo.imageUrl}
          alt={brandConfig.name}
          className="h-9 w-auto"
        />
      ) : (
        <span className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-brand-primary text-white shadow-sm ring-1 ring-black/5 transition-transform duration-200 group-hover:scale-[1.03]">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            className="h-5 w-5"
            aria-hidden="true"
          >
            <rect
              x="3.5"
              y="4.5"
              width="17"
              height="16"
              rx="3"
              stroke="currentColor"
              strokeWidth="1.8"
            />
            <path
              d="M3.5 9.5H20.5"
              stroke="currentColor"
              strokeWidth="1.8"
            />
            <path
              d="M8 3V6M16 3V6"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
            />
            <circle cx="16.5" cy="15" r="2.5" fill="#E11D48" />
            <path
              d="M7.5 15H11.5"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
            />
          </svg>
        </span>
      )}

      <span className="flex flex-col leading-none">
        <span
          className={`text-lg font-bold tracking-tight ${
            inverted ? "text-white" : "text-slate-950"
          }`}
        >
          {brandConfig.logo.wordmark}
        </span>
        {showSubtext && (
          <span
            className={`text-[11px] font-medium tracking-wide ${
              inverted ? "text-slate-300" : "text-slate-500"
            }`}
          >
            {brandConfig.logo.subtext}
          </span>
        )}
      </span>
    </Link>
  );
}
