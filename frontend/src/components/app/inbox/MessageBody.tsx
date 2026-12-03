// A chat message may hold photos, stored as "[photo:<id>]" markers before the text
// (backend/app/services/media.py): product photos the agent sent, or photos a customer sent.

const MARKER = /\[photo:([0-9a-fA-F-]{36})\]\s*/g;

export function splitPhotos(text: string): { ids: string[]; text: string } {
  const ids = [...text.matchAll(MARKER)].map((m) => m[1]);
  return { ids, text: text.replace(MARKER, "").trim() };
}

/** For one-line previews (the conversation list): "📷 Photo" in place of each photo. */
export function previewText(text: string): string {
  const { ids, text: rest } = splitPhotos(text);
  if (!ids.length) return text;
  return `📷 ${ids.length > 1 ? `${ids.length} photos` : "Photo"}${rest ? ` · ${rest.replace(/\n/g, " ")}` : ""}`;
}

/** The message as the owner sees it in the Inbox: its photos, then the text, line by line. */
export default function MessageBody({ businessId, content }: { businessId: string; content: string }) {
  if (!content.includes("[photo:")) return <p className="whitespace-pre-wrap">{content}</p>;
  return (
    <div className="space-y-2">
      {content.split("\n").map((line, i) => {
        const { ids, text } = splitPhotos(line);
        return (
          <div key={i} className="space-y-1">
            {ids.map((photoId) => {
              const src = `/api/v1/businesses/${businessId}/media/${photoId}`;
              return (
                <a key={photoId} href={src} target="_blank" rel="noreferrer" className="block">
                  {/* eslint-disable-next-line @next/next/no-img-element -- private photo served by the backend to the owner */}
                  <img src={src} alt={text ? `Photo: ${text}` : "Photo"} className="max-h-60 rounded-lg bg-mist object-contain" loading="lazy" />
                </a>
              );
            })}
            {text && <p className="whitespace-pre-wrap">{text}</p>}
          </div>
        );
      })}
    </div>
  );
}
