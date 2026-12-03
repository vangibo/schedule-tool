import { NextResponse } from "next/server";

interface ContactPayload {
  name?: string;
  email?: string;
  gymName?: string;
  locations?: string;
  message?: string;
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export async function POST(request: Request) {
  let body: ContactPayload;

  try {
    body = (await request.json()) as ContactPayload;
  } catch {
    return NextResponse.json(
      { error: "Invalid request payload." },
      { status: 400 }
    );
  }

  const name = (body.name ?? "").trim();
  const email = (body.email ?? "").trim();
  const gymName = (body.gymName ?? "").trim();
  const locations = (body.locations ?? "").trim();
  const message = (body.message ?? "").trim();

  if (!name || !email || !gymName || !locations || !message) {
    return NextResponse.json(
      { error: "Please fill in all required fields." },
      { status: 400 }
    );
  }

  if (!EMAIL_REGEX.test(email)) {
    return NextResponse.json(
      { error: "Please enter a valid email address." },
      { status: 400 }
    );
  }

  const resendApiKey = process.env.RESEND_API_KEY;
  const toEmail = process.env.CONTACT_TO_EMAIL;
  const fromEmail =
    process.env.RESEND_FROM_EMAIL || "Spotter <onboarding@resend.dev>";

  if (!resendApiKey || !toEmail) {
    return NextResponse.json(
      {
        error:
          "Email delivery is not configured yet. Set RESEND_API_KEY and CONTACT_TO_EMAIL in the server environment to enable submissions.",
      },
      { status: 503 }
    );
  }

  const textBody = [
    "New Spotter Demo / Contact Request",
    "",
    `Name: ${name}`,
    `Email: ${email}`,
    `Gym / Business Name: ${gymName}`,
    `Number of Locations: ${locations}`,
    "",
    "Message:",
    message,
  ].join("\n");

  try {
    const resendResponse = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${resendApiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: fromEmail,
        to: [toEmail],
        reply_to: email,
        subject: `Spotter Demo Request — ${gymName} (${name})`,
        text: textBody,
      }),
    });

    if (!resendResponse.ok) {
      return NextResponse.json(
        {
          error:
            "The email provider rejected the request. Check RESEND_API_KEY, RESEND_FROM_EMAIL, and CONTACT_TO_EMAIL.",
        },
        { status: 502 }
      );
    }

    return NextResponse.json({ ok: true });
  } catch {
    return NextResponse.json(
      { error: "Failed to reach the email delivery service." },
      { status: 502 }
    );
  }
}
