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
      className="inline-flex items-center gap-2.5 group focus:outline-none focus-visible:ring-2 focus-visible:ring-[#25D98B] rounded-lg"
      aria-label={`${brandConfig.name} home`}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={brandConfig.logo.symbolUrl}
        alt=""
        width={34}
        height={34}
        className="h-8 w-8 shrink-0 transition-transform duration-150 group-hover:scale-[1.03]"
      />

      <span className="flex flex-col leading-none">
        <span
          className={`font-display text-xl font-extrabold tracking-tight ${
            inverted ? "text-white" : "text-[#063F36]"
          }`}
        >
          {brandConfig.logo.wordmark}
        </span>
        {showSubtext && (
          <span
            className={`mt-0.5 text-[11px] font-medium tracking-wide ${
              inverted ? "text-[#D7F8E5]" : "text-[#64736F]"
            }`}
          >
            {brandConfig.logo.subtext}
          </span>
        )}
      </span>
    </Link>
  );
}
