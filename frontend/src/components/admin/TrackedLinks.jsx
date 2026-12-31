import { useState } from "react";
import axios from "axios";

const base = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "") || "";

export default function TrackedLinks({ token }) {
  const [city, setCity] = useState("hamilton");
  const [data, setData] = useState(null);
  const [notice, setNotice] = useState("");
  const [copied, setCopied] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async (event) => {
    event.preventDefault();
    if (!token) { setNotice("Sign in to build links."); return; }
    setBusy(true); setNotice(""); setData(null); setCopied("");
    try {
      const result = await axios.get(`${base}/api/admin/links`, {
        headers: { Authorization: `Bearer ${token}` }, params: { city: city.trim() },
      });
      setData(result.data);
    } catch (error) {
      setNotice(error?.response?.status === 404 ? "City not found." : "Could not build links. Check your access and try again.");
    } finally { setBusy(false); }
  };

  const copy = async (link) => {
    try {
      await navigator.clipboard.writeText(link.url);
      setCopied(link.channel); setNotice("");
    } catch {
      setNotice("Copy did not work here. Select the link text instead.");
    }
  };

  const qr = data?.links.find((link) => link.qr_svg);
  // An <img> data URL never runs anything inside the SVG, unlike injecting the markup.
  const qrHref = qr ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(qr.qr_svg)}` : "";

  return <section className="mt-10 border-t pt-6" data-testid="tracked-links">
    <h2 className="text-xl font-semibold">Tracked links and QR code</h2>
    <p className="mt-1 max-w-3xl text-sm text-muted-foreground">One link per channel, named for this month, so the activity above can tell them apart. Building a link publishes nothing.</p>
    <form className="mt-3 flex flex-wrap items-end gap-2" onSubmit={load}>
      <label>City for links <input aria-label="City for links" required value={city} onChange={(event) => setCity(event.target.value)} className="rounded border bg-background p-2" /></label>
      <button disabled={busy} className="rounded bg-foreground px-4 py-2 text-background disabled:opacity-50">{busy ? "Building..." : "Build links"}</button>
    </form>
    {notice && <p role="alert" className="mt-3 text-destructive">{notice}</p>}
    {data && <>
      {data.real_price_count === 0
        ? <p role="alert" className="mt-3 font-medium text-destructive" data-testid="links-not-ready">{data.city.name} has no live price from a real shop. Do not spend or publish yet: a driver who follows these links will not find a real price.</p>
        : <p className="mt-3 text-sm">{data.real_price_count} live price{data.real_price_count === 1 ? "" : "s"} from real shops in {data.city.name}. City status: {data.city.launch_status}.</p>}
      <p className="mt-1 text-sm text-muted-foreground">Links point to {data.base_url}. Open one before publishing to confirm it is the address you expect.</p>
      <ul className="mt-3 divide-y">
        {data.links.map((link) => <li key={link.channel} className="flex flex-wrap items-center gap-2 py-2" data-testid="tracked-link">
          <span className="w-24 font-medium">{link.label}</span>
          <code className="min-w-0 flex-1 break-all text-xs">{link.url}</code>
          <button type="button" onClick={() => copy(link)} aria-label={`Copy ${link.label} link`} className="rounded border px-3 py-1 text-sm">{copied === link.channel ? "Copied" : "Copy"}</button>
        </li>)}
      </ul>
      {qr && <div className="mt-3 flex flex-wrap items-center gap-4">
        <img src={qrHref} alt={`QR code for ${qr.url}`} className="h-40 w-40 bg-white" />
        <a href={qrHref} download={`${qr.campaign}.svg`} className="rounded border px-3 py-2 text-sm font-medium">Download QR code (SVG)</a>
      </div>}
    </>}
  </section>;
}
