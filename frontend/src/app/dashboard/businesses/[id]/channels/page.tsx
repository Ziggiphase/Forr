"use client";

import { useParams } from "next/navigation";
import { useCallback, useState } from "react";
import { Camera, CheckCircle2, Copy, MessageCircle, MessagesSquare, Send } from "lucide-react";
import { TelegramForm, WhatsAppForm } from "@/components/app/channels/ConnectForms";
import Dialog from "@/components/app/Dialog";
import { Badge, buttonClass, Card, ErrorState, NotFoundState, PageHeader, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";

type Channels = {
  telegram: { connected: boolean; bot_username: string | null; mode: "webhook" | "polling" };
  whatsapp: { connected: boolean; phone_number: string | null; webhook_url: string | null };
};
type ChannelKey = "telegram" | "whatsapp";

export default function ChannelsPage() {
  const { id } = useParams<{ id: string }>();
  const [state, reload] = useLoad(useCallback(() => api<Channels>(`/businesses/${id}/channels`), [id]));
  const [confirm, setConfirm] = useState<ChannelKey | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function disconnect(channel: ChannelKey) {
    setBusy(true);
    setError("");
    try {
      await api(`/businesses/${id}/integrations/${channel}`, { method: "DELETE" });
      setConfirm(null);
      reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  if (state.status === "loading") return <Skeleton className="mx-auto h-96 w-full max-w-4xl" />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;
  const c = state.data;
  const name = { telegram: "Telegram", whatsapp: "WhatsApp" };

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6">
      <PageHeader title="Channels" subtitle="Where customers can message your agent." />

      <ChannelCard
        icon={<MessageCircle className="h-6 w-6" aria-hidden />}
        name="WhatsApp"
        detail="Through your Twilio account"
        connected={c.whatsapp.connected}
        onDisconnect={() => setConfirm("whatsapp")}
      >
        {c.whatsapp.connected ? (
          <div className="space-y-4 text-sm">
            <p className="text-ink">
              Replies are sent from{" "}
              {c.whatsapp.phone_number ? (
                <span className="font-semibold">{c.whatsapp.phone_number}</span>
              ) : (
                <span className="text-slate">your Twilio number (it&apos;s recorded from the first message a customer sends)</span>
              )}
              .
            </p>
            <div>
              <p className="font-medium text-ink">Last step, in Twilio</p>
              <p className="mt-1 text-slate">In your Twilio WhatsApp settings, paste this into &ldquo;When a message comes in&rdquo; (method POST):</p>
              {c.whatsapp.webhook_url ? (
                <CopyField value={c.whatsapp.webhook_url} />
              ) : (
                <p className="mt-2 rounded-lg bg-coral-tint px-3 py-2 text-ink">
                  Forr doesn&apos;t know its public address yet, so it can&apos;t show the webhook. Set <code className="font-mono">PUBLIC_BASE_URL</code> in the
                  server&apos;s <code className="font-mono">.env</code> (for example your ngrok address) and restart the backend.
                </p>
              )}
            </div>
          </div>
        ) : (
          <WhatsAppForm businessId={id} onConnected={reload} />
        )}
      </ChannelCard>

      <ChannelCard
        icon={<Send className="h-6 w-6" aria-hidden />}
        name="Telegram"
        detail="Through your own Telegram bot"
        connected={c.telegram.connected}
        onDisconnect={() => setConfirm("telegram")}
      >
        {c.telegram.connected ? (
          <div className="space-y-2 text-sm">
            <p className="text-ink">
              Forr answers messages sent to{" "}
              {c.telegram.bot_username ? (
                <a href={`https://t.me/${c.telegram.bot_username}`} target="_blank" rel="noopener noreferrer" className="font-semibold text-coral">
                  @{c.telegram.bot_username}
                </a>
              ) : (
                "your bot"
              )}
              . Share that link on your page, flyers and stories so customers can start a chat.
            </p>
            {c.telegram.bot_username && <CopyField value={`https://t.me/${c.telegram.bot_username}`} />}
          </div>
        ) : (
          <TelegramForm businessId={id} onConnected={reload} />
        )}
      </ChannelCard>

      <div className="grid gap-4 sm:grid-cols-2">
        {[
          { icon: <Camera className="h-5 w-5" aria-hidden />, label: "Instagram" },
          { icon: <MessagesSquare className="h-5 w-5" aria-hidden />, label: "Facebook Messenger" },
        ].map((s) => (
          <Card key={s.label} className="flex items-center gap-3 border-dashed p-5 text-slate">
            {s.icon}
            <span className="font-medium">{s.label}</span>
            <Badge>Coming soon</Badge>
          </Card>
        ))}
      </div>

      <Dialog open={confirm !== null} onClose={() => setConfirm(null)} title={`Disconnect ${confirm ? name[confirm] : ""}?`}>
        {confirm && (
          <div className="space-y-4">
            <p className="text-sm text-ink">
              Customers who message you on {name[confirm]} won&apos;t get answers from Forr until you connect it again. Past conversations stay in your Inbox.
            </p>
            {error && (
              <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
                {error}
              </p>
            )}
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setConfirm(null)} className={buttonClass.secondary}>
                Keep connected
              </button>
              <button type="button" disabled={busy} onClick={() => disconnect(confirm)} className="rounded-lg bg-error px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">
                {busy ? "Disconnecting…" : "Disconnect"}
              </button>
            </div>
          </div>
        )}
      </Dialog>
    </div>
  );
}

function ChannelCard({
  icon,
  name,
  detail,
  connected,
  onDisconnect,
  children,
}: {
  icon: React.ReactNode;
  name: string;
  detail: string;
  connected: boolean;
  onDisconnect: () => void;
  children: React.ReactNode;
}) {
  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-coral">{icon}</span>
        <div className="min-w-0 flex-1">
          <h2 className="font-semibold text-ink">{name}</h2>
          <p className="text-sm text-slate">{detail}</p>
        </div>
        {connected ? (
          <>
            <span className="inline-flex items-center gap-1 text-sm font-medium text-ink">
              <CheckCircle2 className="h-4 w-4 text-coral" aria-hidden /> Connected
            </span>
            <button type="button" onClick={onDisconnect} className="text-sm font-medium text-slate hover:text-error">
              Disconnect
            </button>
          </>
        ) : (
          <Badge>Not connected</Badge>
        )}
      </div>
      <div className="mt-5 border-t border-line pt-5">{children}</div>
    </Card>
  );
}

function CopyField({ value }: { value: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="mt-2 flex items-center gap-2">
      <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap rounded-lg bg-mist px-3 py-2 font-mono text-xs text-ink">{value}</code>
      <button
        type="button"
        onClick={() => navigator.clipboard.writeText(value).then(() => setCopied(true), () => setCopied(false))}
        className={buttonClass.secondary}
      >
        <Copy className="h-4 w-4" aria-hidden /> {copied ? "Copied" : "Copy"}
      </button>
    </div>
  );
}
