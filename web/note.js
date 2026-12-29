// The night as plain text, so it can go into an email or a chat.
const SAYS = { wake: "Wake the human", watch: "Keep watching", "let go": "Let it go" };
const far = (km) => (km < 10 ? km.toFixed(2) : Math.round(km).toLocaleString("en"));
const time = (iso) => new Date(iso).toLocaleString("en-GB", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });

export function shiftNote(night) {
  const { summary: sum, cases } = night, keys = sum.captain?.keys || [];
  const rank = { wake: 0, watch: 1, "let go": 2 };
  const first = (c) => { const i = keys.findIndex(([a, b]) => c.sat_id === a && c.other_id === b); return i < 0 ? 99 : i; };
  const sorted = [...cases].sort((a, b) => first(a) - first(b) || rank[a.human || a.answer] - rank[b.human || b.answer] || a.km - b.km);
  const line = (c) => `- ${c.sat} and ${c.other}, ${time(c.tca)} UTC, ${far(c.km)} km apart. ${c.human ? `A person said: ${SAYS[c.human]}` : `The crew says: ${SAYS[c.answer]}`}`;
  const urgent = sorted.filter((c) => (c.human || c.answer) === "wake").length;
  return [`Night Shift, ${time(sum.started_at)} UTC${night.saved_example ? " (saved example)" : ""}`,
    `${sum.total.toLocaleString("en")} close passes were listed. We kept ${cases.length}, and ${urgent} of them need${urgent === 1 ? "s" : ""} a person.`, "",
    ...sorted.slice(0, 12).map(line), ...(sorted.length > 12 ? [`And ${sorted.length - 12} more in the app.`] : []), "",
    "Made from rough public data. Never use it to steer a real satellite."].join("\n");
}
