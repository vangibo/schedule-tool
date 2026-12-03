import Script from "next/script";

/**
 * Optional analytics hook.
 * Set NEXT_PUBLIC_ANALYTICS_ID in .env.local (e.g. a Google Analytics G-XXXXXXX ID)
 * to activate pageview tracking without editing component code.
 */
export function Analytics() {
  const analyticsId = process.env.NEXT_PUBLIC_ANALYTICS_ID;

  if (!analyticsId) {
    return null;
  }

  return (
    <>
      <Script
        src={`https://www.googletagmanager.com/gtag/js?id=${analyticsId}`}
        strategy="afterInteractive"
      />
      <Script id="spotter-analytics" strategy="afterInteractive">
        {`
          window.dataLayer = window.dataLayer || [];
          function gtag(){dataLayer.push(arguments);}
          gtag('js', new Date());
          gtag('config', '${analyticsId}');
        `}
      </Script>
    </>
  );
}
