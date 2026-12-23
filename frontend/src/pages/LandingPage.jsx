import {
  Copy01Icon,
  CopyCheckIcon,
  Download01Icon,
  QrCode01Icon,
} from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useRef, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { Link } from "react-router-dom";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "../components/ui/accordion";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import SectionHeading from "@/components/ui/SectionHeading";
import { faqs, features, steps } from "../constants";
import {
  createUrl,
  getAccessToken,
  getCurrentUser,
  getShortUrl,
} from "../lib/api";
import {
  focusClass,
  inputClass,
  primaryButtonClass,
  secondaryButtonClass,
} from "../lib/classes";

const LandingPage = () => {
  const [signedIn, setSignedIn] = useState(() => Boolean(getAccessToken()));

  // A stored token alone does not mean signed in (it may be expired, and the
  // backend rejects invalid tokens instead of treating them as guest).
  // Validate it; getCurrentUser clears a dead token, restoring guest mode.
  useEffect(() => {
    if (!getAccessToken()) {
      return;
    }
    let cancelled = false;
    getCurrentUser().then((me) => {
      if (!cancelled) {
        setSignedIn(Boolean(me));
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);
  const [longUrl, setLongUrl] = useState("");
  const [result, setResult] = useState(null);
  const [resultCode, setResultCode] = useState(null);
  const [qrOpen, setQrOpen] = useState(false);
  const [error, setError] = useState(null);
  const [creating, setCreating] = useState(false);
  const [copied, setCopied] = useState(false);
  const qrSvgRef = useRef(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const { url } = await createUrl({ long_url: longUrl.trim() });
      setResult(getShortUrl(url.short_code));
      setResultCode(url.short_code);
      setQrOpen(false);
      setCopied(false);
      setLongUrl("");
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  };

  // Same QR-to-PNG rendering as the dashboard: serialize the SVG, rasterize
  // it at 1024px with a quiet zone, download as {code}-qrcode.png.
  const handleDownloadQr = async () => {
    const svg = qrSvgRef.current;
    if (!svg) {
      return;
    }
    try {
      const markup = new XMLSerializer().serializeToString(svg);
      const svgUrl = URL.createObjectURL(
        new Blob([markup], { type: "image/svg+xml;charset=utf-8" }),
      );
      const img = new Image();
      await new Promise((resolve, reject) => {
        img.onload = resolve;
        img.onerror = reject;
        img.src = svgUrl;
      });
      URL.revokeObjectURL(svgUrl);

      const size = 1024;
      const quietZone = 128;
      const canvas = document.createElement("canvas");
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, size, size);
      const inner = size - quietZone * 2;
      ctx.drawImage(img, quietZone, quietZone, inner, inner);

      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, "image/png"),
      );
      if (!blob) {
        throw new Error("Could not generate the QR image");
      }
      const filename = `${resultCode}-qrcode.png`;
      const pngUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = pngUrl;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(pngUrl);
    } catch {
      setError("Could not download the QR code. Try again later.");
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(result);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not copy the url. Copy it from the address bar instead.");
    }
  };

  return (
    <div className="space-y-20 py-10 lg:pt-0">
      {/* Hero */}
      <section className="grid grid-cols-1 items-center gap-12 lg:min-h-[calc(100dvh-6.25rem)] lg:grid-cols-2 lg:gap-16">
        <div>
          <h1 className="mt-6 font-display text-[clamp(2.25rem,9vw,4rem)] uppercase leading-none lg:mt-0 lg:text-[clamp(3rem,9vh,5.5rem)]">
            Long urls
            <span className="inline-block bg-black px-3 text-white">in.</span>
            <br />
            Short urls
            <br />
            <span className="inline-block bg-black px-3 text-white">out.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed lg:mt-8 xl:text-xl">
            Shortli turns long, ugly URLs into short ones you can actually
            share. Add a title, claim a custom alias, or set an expiry date.
            That is the whole product.
          </p>
          <div className="mt-8 flex flex-wrap gap-4 lg:mt-10">
            <a
              href="#shorten"
              className={`${primaryButtonClass} xl:px-8 xl:py-4 xl:text-base`}
            >
              Shorten a url
            </a>
            <Link
              to="/dashboard"
              className={`${secondaryButtonClass} xl:px-8 xl:py-4 xl:text-base`}
            >
              View dashboard
            </Link>
          </div>
          <p className="mt-8 flex flex-wrap items-center gap-x-4 gap-y-2 font-mono text-xs uppercase tracking-[0.15em] lg:mt-10 lg:text-sm">
            <span>6-char codes</span>
            <span aria-hidden="true" className="inline-block size-2 bg-black" />
            <span>Custom aliases</span>
            <span aria-hidden="true" className="inline-block size-2 bg-black" />
            <span>Titles + expiry</span>
          </p>
        </div>

        <div className="flex flex-col gap-6 [@media(max-height:850px)]:gap-4">
          <form
            id="shorten"
            onSubmit={handleSubmit}
            className="scroll-mt-24 border-[3px] border-black bg-white p-5 lg:p-7"
          >
            <label
              htmlFor="guestLongUrl"
              className="font-display text-sm uppercase leading-none lg:text-base"
            >
              Long url
            </label>
            <input
              id="guestLongUrl"
              name="guestLongUrl"
              type="url"
              required
              maxLength={2048}
              value={longUrl}
              onChange={(event) => setLongUrl(event.target.value)}
              placeholder="https://example.com/very/long/path"
              className={`${inputClass} lg:py-4 lg:text-base`}
            />
            <div className="mt-4 flex flex-wrap items-center gap-4 lg:mt-6">
              <button
                type="submit"
                disabled={creating}
                className={`${primaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black xl:px-8 xl:py-4 xl:text-base`}
              >
                {creating ? (
                  <span className="inline-flex items-center gap-2">
                    <Spinner size={14} />
                    Creating...
                  </span>
                ) : (
                  "Shorten"
                )}
              </button>
              <p className="font-mono text-xs lg:text-sm">
                {signedIn
                  ? "Signed in: saved to your dashboard."
                  : "No account needed. Guest links expire in 24 hours."}
              </p>
            </div>
            <ErrorMessage className="mt-4">{error}</ErrorMessage>
            {result && (
              <>
                <div className="mt-4 flex flex-col gap-3 border-[3px] border-black bg-[#F0F0F0] px-4 py-3">
                  <a
                    href={result}
                    target="_blank"
                    rel="noreferrer"
                    className="min-w-0 break-all font-mono text-sm font-bold text-[#0000FF] underline decoration-[3px] underline-offset-4"
                  >
                    {result}
                  </a>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={handleCopy}
                      aria-label={copied ? "Copied" : "Copy short url"}
                      className={`inline-flex shrink-0 cursor-pointer items-center border-[3px] border-black px-3 py-2 active:border-[5px] ${copied ? "bg-black text-white" : "bg-white hover:bg-black hover:text-white"} ${focusClass}`}
                    >
                      <HugeiconsIcon
                        icon={copied ? CopyCheckIcon : Copy01Icon}
                        size={16}
                        strokeWidth={2}
                        aria-hidden="true"
                      />
                    </button>
                    <button
                      type="button"
                      onClick={() => setQrOpen((open) => !open)}
                      aria-expanded={qrOpen}
                      aria-controls="guest-qr"
                      aria-label={qrOpen ? "Hide QR code" : "Show QR code"}
                      className={`inline-flex shrink-0 cursor-pointer items-center border-[3px] border-black px-3 py-2 active:border-[5px] ${qrOpen ? "bg-black text-white" : "bg-white hover:bg-black hover:text-white"} ${focusClass}`}
                    >
                      <HugeiconsIcon
                        icon={QrCode01Icon}
                        size={16}
                        strokeWidth={2}
                        aria-hidden="true"
                      />
                    </button>
                  </div>
                  {!signedIn && (
                    <p className="font-mono text-xs">
                      This short url expires in 24 hours.
                    </p>
                  )}
                </div>
                {qrOpen && (
                  <div
                    id="guest-qr"
                    className="mt-4 flex flex-wrap items-center gap-4 border-[3px] border-black bg-[#F0F0F0] px-4 py-3"
                  >
                    <QRCodeSVG
                      ref={qrSvgRef}
                      value={result}
                      size={144}
                      level="M"
                      marginSize={0}
                      bgColor="#FFFFFF"
                      fgColor="#000000"
                    />
                    <div>
                      <p className="font-mono text-xs uppercase tracking-[0.15em]">
                        Scan to open
                      </p>
                      <button
                        type="button"
                        onClick={handleDownloadQr}
                        aria-label="Download QR code as PNG"
                        className={`mt-3 inline-flex cursor-pointer items-center gap-2 border-[3px] border-black bg-black px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] text-white hover:bg-white hover:text-black active:border-[5px] ${focusClass}`}
                      >
                        <HugeiconsIcon
                          icon={Download01Icon}
                          size={16}
                          strokeWidth={2}
                          aria-hidden="true"
                        />
                        Download PNG
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
            {!signedIn && (
              <p className="mt-3 font-mono text-xs lg:mt-4 lg:text-sm">
                Want titles, custom aliases, and a dashboard?{" "}
                <Link to="/auth" className="font-bold underline">
                  Create a free account
                </Link>
                .
              </p>
            )}
          </form>

          {/* Example url card hidden for now.
          <div className="border-[5px] border-black bg-white">
            <div className="flex items-center justify-between border-b-[3px] border-black px-5 py-3 [@media(max-height:850px)]:py-2">
              <span className="font-display text-sm uppercase tracking-wide">
                Example url
              </span>
              <span className="font-mono text-xs uppercase tracking-[0.2em]">
                Before / after
              </span>
            </div>
            <dl>
              <div className="border-b-[3px] border-black px-5 py-4 [@media(max-height:850px)]:py-3">
                <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                  Long url
                </dt>
                <dd className="mt-2 break-all font-mono text-sm leading-relaxed [@media(max-height:850px)]:text-xs">
                  https://example.com/products/very-long-product-name-12345
                </dd>
              </div>
              <div className="border-b-[3px] border-black px-5 py-4 [@media(max-height:850px)]:py-3">
                <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                  Short code
                </dt>
                <dd className="mt-2 font-display text-3xl uppercase leading-none [@media(max-height:850px)]:text-2xl">
                  /abc123
                </dd>
              </div>
              <div className="flex gap-8 border-b-[3px] border-black px-5 py-4 [@media(max-height:850px)]:py-3">
                <div>
                  <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                    Title
                  </dt>
                  <dd className="mt-2 text-base font-semibold">
                    Summer sale page
                  </dd>
                </div>
                <div>
                  <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                    Expires
                  </dt>
                  <dd className="mt-2 text-base font-semibold">Never</dd>
                </div>
              </div>
            </dl>
            <p className="bg-black px-5 py-3 font-mono text-xs uppercase tracking-[0.15em] text-white [@media(max-height:850px)]:py-2 [@media(max-height:850px)]:text-[10px]">
              Clicks redirect instantly. No account needed to visit.
            </p>
          </div>
          */}
        </div>
      </section>

      {/* How it works */}
      <section>
        <SectionHeading kicker="01 - How it works" title="Three steps. Done." />
        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
          {steps.map((step) => (
            <article
              key={step.number}
              className={`group border-[3px] border-black bg-white p-6 hover:bg-black hover:text-white ${focusClass}`}
            >
              <p className="font-display text-5xl leading-none">
                {step.number}
              </p>
              <h3 className="mt-6 text-[22px] font-semibold uppercase leading-[1.2]">
                {step.title}
              </h3>
              <p className="mt-3 leading-relaxed">{step.body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="grid grid-cols-1 gap-10 lg:grid-cols-[1fr_1.5fr] lg:gap-16">
        <div>
          <SectionHeading
            kicker="02 - Features"
            title="Built for urls that travel."
          />
          <p className="mt-6 max-w-md leading-relaxed">
            No ads between the click and the destination. No tracking pages.
            Just a short url that keeps working until you decide otherwise.
          </p>
          <Link to="/auth" className={`${secondaryButtonClass} mt-8`}>
            Create an account
          </Link>
        </div>
        <ul>
          {features.map((feature) => (
            <li
              key={feature.name}
              className="border-t-[3px] border-black py-4 last:border-b-[3px]"
            >
              <div className="flex flex-col gap-1 sm:flex-row sm:gap-8">
                <h3 className="w-44 shrink-0 text-base font-semibold uppercase tracking-wide">
                  {feature.name}
                </h3>
                <p className="leading-relaxed">{feature.body}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      {/* FAQ */}
      <section className="grid grid-cols-1 gap-10 lg:grid-cols-[1fr_1.5fr] lg:gap-16">
        <div>
          <SectionHeading kicker="03 - FAQ" title="Asked often." />
          <p className="mt-6 max-w-md leading-relaxed">
            Short answers, no fine print. Everything here is how Shortli already
            behaves today.
          </p>
        </div>
        <Accordion className="rounded-none border-[3px] border-black bg-white shadow-none">
          {faqs.map((faq) => (
            <AccordionItem
              key={faq.question}
              value={faq.question}
              className="border-black not-last:border-b-[3px] data-open:bg-white"
            >
              <AccordionTrigger
                className={`p-5 font-display text-base uppercase tracking-wide hover:no-underline ${focusClass}`}
              >
                {faq.question}
              </AccordionTrigger>
              <AccordionContent className="px-5 text-base leading-relaxed">
                <p>{faq.answer}</p>
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </section>

      {/* Final CTA */}
      <section className="border-[5px] border-black bg-black px-6 py-16 text-white sm:px-12">
        <p className="font-mono text-sm uppercase tracking-[0.2em]">
          No ads. No friction.
        </p>
        <h2 className="mt-4 font-display text-5xl uppercase leading-[1.05] sm:text-6xl">
          Make it short.
        </h2>
        <p className="mt-5 max-w-xl text-lg leading-relaxed">
          Paste a url and it just works. Create a free account when you want
          titles, custom aliases, and a dashboard that keeps them.
        </p>
        <Link
          to="/auth"
          className="mt-8 inline-flex items-center justify-center border-[3px] border-white bg-white px-6 py-3 text-sm font-semibold uppercase tracking-[0.15em] text-black hover:bg-black hover:text-white active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF]"
        >
          Create a free account
        </Link>
      </section>
    </div>
  );
};

export default LandingPage;
