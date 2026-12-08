import nodemailer from "nodemailer";

export async function sendEmail({ to, subject, html }) {
  const host = process.env.BREVO_SMTP_HOST || "smtp-relay.brevo.com";
  const port = Number.parseInt(process.env.BREVO_SMTP_PORT || "2525", 10);
  const user = process.env.BREVO_SMTP_USER;
  const pass = process.env.BREVO_SMTP_KEY;
  const senderEmail = process.env.BREVO_SENDER_EMAIL;
  const senderName = process.env.BREVO_SENDER_NAME || "Aarogya Food Safety";

  if (!user || !pass || !senderEmail) {
    throw new Error("Brevo SMTP is not configured. Set BREVO_SMTP_USER, BREVO_SMTP_KEY, and BREVO_SENDER_EMAIL.");
  }

  try {
    const transporter = nodemailer.createTransport({
      host,
      port,
      secure: port === 465,
      auth: { user, pass },
      connectionTimeout: 10000,
      greetingTimeout: 10000,
      socketTimeout: 15000,
    });

    const styledHtml = `
      <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 8px; overflow: hidden; background-color: #ffffff;">
        <div style="background-color: #0f172a; padding: 24px; text-align: center;">
          <h1 style="color: #ffffff; margin: 0; font-size: 24px; font-weight: 700; letter-spacing: 1px;">AAROGYA</h1>
          <p style="color: #94a3b8; margin: 4px 0 0 0; font-size: 13px;">Food Safety & Grievance Portal</p>
        </div>
        <div style="padding: 24px; color: #334155; line-height: 1.6; font-size: 15px;">
          ${html}
        </div>
        <div style="background-color: #f8fafc; padding: 16px; text-align: center; border-top: 1px solid #e2e8f0; color: #64748b; font-size: 12px;">
          <p style="margin: 0;">This is an automated notification from the Aarogya Food Safety Grievance Portal.</p>
          <p style="margin: 4px 0 0 0;">Please do not reply to this email.</p>
        </div>
      </div>
    `;

    const info = await transporter.sendMail({
      from: { name: senderName, address: senderEmail },
      to,
      subject,
      html: styledHtml,
    });

    console.log("Message sent: %s", info.messageId);
  } catch (error) {
    console.error("Error sending email via Brevo SMTP:", error);
    throw error;
  }
}
