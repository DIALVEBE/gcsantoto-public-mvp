"""SMTP implementation for transactional email delivery."""

from email.message import EmailMessage
from email.utils import formataddr
from html import escape
import smtplib
import ssl


class SmtpEmailSender:
    """Send gcSantoto transactional messages through a configurable SMTP server."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        from_email: str,
        from_name: str,
        use_tls: bool = True,
        timeout_seconds: int = 20,
        delivery_override: str = "",
    ) -> None:
        """Store SMTP connection and sender settings.

        Args:
            host: SMTP server hostname.
            port: SMTP server port.
            username: SMTP login username.
            password: SMTP application password.
            from_email: Sender email address.
            from_name: Sender display name.
            use_tls: Whether to upgrade the connection with STARTTLS.
            timeout_seconds: Maximum SMTP network wait time.
            delivery_override: Optional development mailbox that receives every
                message instead of the account email.
        """

        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.from_name = from_name
        self.use_tls = use_tls
        self.timeout_seconds = timeout_seconds
        self.delivery_override = delivery_override.strip()

    def send_password_reset(
        self,
        recipient_email: str,
        recipient_name: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        """Send a plain-text and HTML password recovery message.

        Args:
            recipient_email: Destination email address.
            recipient_name: Destination user's display name.
            reset_url: One-time frontend URL containing the raw recovery token.
            expires_in_minutes: Number of minutes before the link expires.

        Raises:
            ValueError: If required SMTP settings are missing.
            smtplib.SMTPException: If the SMTP server rejects delivery.
            OSError: If the SMTP server cannot be reached.
        """

        self._validate_configuration()
        delivery_email = self.delivery_override or recipient_email
        message = self._build_password_reset_message(
            recipient_email=recipient_email,
            delivery_email=delivery_email,
            recipient_name=recipient_name,
            reset_url=reset_url,
            expires_in_minutes=expires_in_minutes,
        )

        with smtplib.SMTP(self.host, self.port, timeout=self.timeout_seconds) as smtp:
            smtp.ehlo()
            if self.use_tls:
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)

    def send_notification(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
    ) -> None:
        """Send a plain-text and HTML institutional notification."""

        self._validate_configuration()
        delivery_email = self.delivery_override or recipient_email
        message = self._build_notification_message(
            recipient_email=recipient_email,
            delivery_email=delivery_email,
            recipient_name=recipient_name,
            subject=subject,
            body=body,
        )
        with smtplib.SMTP(self.host, self.port, timeout=self.timeout_seconds) as smtp:
            smtp.ehlo()
            if self.use_tls:
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)

    def _build_password_reset_message(
        self,
        recipient_email: str,
        delivery_email: str,
        recipient_name: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> EmailMessage:
        """Build the multipart recovery message without exposing passwords."""

        greeting_name = recipient_name.strip() or "usuario"
        html_greeting_name = escape(greeting_name)
        html_reset_url = escape(reset_url, quote=True)
        message = EmailMessage()
        message["Subject"] = "Recuperación de contraseña de gcSantoto"
        message["From"] = formataddr((self.from_name, self.from_email))
        message["To"] = delivery_email
        if delivery_email.lower() != recipient_email.lower():
            message["X-gcSantoto-Original-Recipient"] = recipient_email
        message.set_content(
            f"Hola, {greeting_name}.\n\n"
            "Recibimos una solicitud para restablecer tu contraseña de gcSantoto.\n"
            f"Abre este enlace dentro de los próximos {expires_in_minutes} minutos:\n\n"
            f"{reset_url}\n\n"
            "El enlace solo puede utilizarse una vez. Si no hiciste esta solicitud, "
            "puedes ignorar este mensaje; tu contraseña no cambiará.\n\n"
            "Universidad Santo Tomás Seccional Tunja"
        )
        message.add_alternative(
            f"""
            <!doctype html>
            <html lang="es">
              <body style="margin:0;background:#f4f6f9;font-family:Arial,sans-serif;color:#1f2937;">
                <div style="max-width:620px;margin:0 auto;padding:32px 16px;">
                  <div style="background:#ffffff;border:1px solid #dbe2ea;border-radius:8px;padding:32px;">
                    <p style="margin:0 0 18px;color:#00529b;font-size:14px;font-weight:700;">gcSantoto</p>
                    <h1 style="margin:0 0 20px;font-size:24px;line-height:1.3;">Recuperación de contraseña</h1>
                    <p style="margin:0 0 14px;line-height:1.6;">Hola, {html_greeting_name}.</p>
                    <p style="margin:0 0 22px;line-height:1.6;">
                      Recibimos una solicitud para restablecer tu contraseña. Este enlace vence en
                      {expires_in_minutes} minutos y solo puede utilizarse una vez.
                    </p>
                    <p style="margin:0 0 24px;">
                      <a href="{html_reset_url}" style="display:inline-block;background:#00529b;color:#ffffff;text-decoration:none;padding:12px 18px;border-radius:6px;font-weight:700;">
                        Crear nueva contraseña
                      </a>
                    </p>
                    <p style="margin:0;color:#5f6b7a;font-size:13px;line-height:1.6;">
                      Si no hiciste esta solicitud, ignora este mensaje. Tu contraseña no cambiará.
                    </p>
                  </div>
                </div>
              </body>
            </html>
            """,
            subtype="html",
        )
        return message

    def _build_notification_message(
        self,
        recipient_email: str,
        delivery_email: str,
        recipient_name: str,
        subject: str,
        body: str,
    ) -> EmailMessage:
        """Build a notification message for academic reminders."""

        greeting_name = recipient_name.strip() or "docente"
        html_greeting_name = escape(greeting_name)
        html_body = escape(body).replace("\n", "<br>")
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = formataddr((self.from_name, self.from_email))
        message["To"] = delivery_email
        if delivery_email.lower() != recipient_email.lower():
            message["X-gcSantoto-Original-Recipient"] = recipient_email
        message.set_content(f"Hola, {greeting_name}.\n\n{body}\n\nUniversidad Santo Tomás Seccional Tunja")
        message.add_alternative(
            f"""
            <!doctype html>
            <html lang="es">
              <body style="margin:0;background:#f4f6f9;font-family:Arial,sans-serif;color:#1f2937;">
                <div style="max-width:680px;margin:0 auto;padding:32px 16px;">
                  <div style="background:#ffffff;border:1px solid #dbe2ea;border-radius:8px;padding:32px;">
                    <p style="margin:0 0 18px;color:#00529b;font-size:14px;font-weight:700;">gcSantoto</p>
                    <h1 style="margin:0 0 20px;font-size:22px;line-height:1.3;">{escape(subject)}</h1>
                    <p style="margin:0 0 14px;line-height:1.6;">Hola, {html_greeting_name}.</p>
                    <p style="margin:0;line-height:1.7;">{html_body}</p>
                    <p style="margin:24px 0 0;color:#5f6b7a;font-size:13px;line-height:1.6;">
                      Universidad Santo Tomás Seccional Tunja
                    </p>
                  </div>
                </div>
              </body>
            </html>
            """,
            subtype="html",
        )
        return message

    def _validate_configuration(self) -> None:
        """Reject incomplete SMTP configuration before opening a connection."""

        if not self.host or not self.from_email:
            raise ValueError("SMTP host and sender email must be configured.")
        if self.username and not self.password:
            raise ValueError("SMTP password must be configured when a username is provided.")
