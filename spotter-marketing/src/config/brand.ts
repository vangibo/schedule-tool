export interface NavItem {
  label: string;
  href: string;
}

export const brandConfig = {
  name: "Spotter",
  legalName: "Spotter",
  tagline: "Your team, in sync.",
  description:
    "Spotter makes coach scheduling effortless. Release shifts, find coverage and keep your entire team in sync with one simple platform.",
  logo: {
    /** Set a custom image path (e.g. "/logo.svg") to override the built-in SVG mark */
    imageUrl: "",
    markText: "S",
    wordmark: "Spotter",
    subtext: "Coach Scheduling Platform",
  },
  colors: {
    /** Keep in sync with CSS custom properties in src/app/globals.css */
    primary: "#132356",
    accent: "#E11D48",
    accentSoft: "#FFF1F2",
    surface: "#F8FAFC",
    ink: "#0F172A",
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
