export interface NavItem {
  label: string;
  href: string;
}

export const brandConfig = {
  name: "Spotter",
  legalName: "Spotter",
  tagline: "Your team, in sync.",
  motto: "Find. Claim. Coach.",
  description:
    "Spotter makes coach scheduling effortless. Release shifts, find coverage and keep your entire team in sync with one simple platform.",
  logo: {
    symbolUrl: "/assets/spotter-symbol.svg",
    lockupUrl: "/assets/spotter-lockup.svg",
    wordmark: "Spotter",
    subtext: "Find. Claim. Coach.",
  },
  colors: {
    /** Keep in sync with CSS custom properties in src/app/globals.css */
    primary: "#063F36",
    deep: "#003B32",
    accentMint: "#25D98B",
    softMint: "#D7F8E5",
    snow: "#FAFBF9",
    ink: "#102F2B",
    muted: "#64736F",
    border: "#E4EBE7",
  },
  urls: {
    siteUrl:
      process.env.NEXT_PUBLIC_SITE_URL || "https://spotter.example.com",
    appLoginUrl:
      process.env.NEXT_PUBLIC_APP_LOGIN_URL ||
      "https://schedule-tool-production-a6ac197a.up.railway.app/accounts/login/",
  },
  navItems: [
    { label: "Home", href: "/" },
    { label: "Features", href: "/features" },
    { label: "How It Works", href: "/how-it-works" },
    { label: "Pricing", href: "/pricing" },
    { label: "Contact", href: "/contact" },
  ] satisfies NavItem[],
} as const;
