import { Link } from "react-router-dom";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "../components/ui/accordion";
import SectionHeading from "@/components/ui/SectionHeading";

const primaryButtonClass =
  "inline-flex items-center justify-center border-[3px] border-black bg-black px-6 py-3 text-sm font-semibold uppercase tracking-[0.15em] text-white hover:bg-white hover:text-black active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF]";

const secondaryButtonClass =
  "inline-flex items-center justify-center border-[3px] border-black bg-white px-6 py-3 text-sm font-semibold uppercase tracking-[0.15em] text-black hover:bg-black hover:text-white active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF]";

const focusClass =
  "focus-visible:outline-2 focus-visible:outline-[#0000FF] focus-visible:-outline-offset-2";

const steps = [
  {
    number: "01",
    title: "Paste the long link",
    body: "Drop in any web address. The longer and uglier it is, the better the before picture.",
  },
  {
    number: "02",
    title: "Make it yours",
    body: "Add a title so you recognise it later, pick a custom 6-character alias, or set an expiry date.",
  },
  {
    number: "03",
    title: "Share it anywhere",
    body: "Send the short code in a message, a post, or print. Anyone who opens it lands on your destination.",
  },
];

const features = [
  {
    name: "Custom aliases",
    body: "Claim a memorable 6-character code instead of a random one. Letters, digits, dashes, and underscores.",
  },
  {
    name: "Titles",
    body: "Give every link a human label, so your dashboard reads like a list of projects, not a pile of URLs.",
  },
  {
    name: "Expiry dates",
    body: "Set a deadline on time-sensitive links. After it passes, the short link stops redirecting.",
  },
  {
    name: "Your dashboard",
    body: "Every link you create lives in one place, tied to your account and listed newest first.",
  },
  {
    name: "Public redirects",
    body: "Visitors never need an account. Opening a short link always lands directly on the destination.",
  },
];

const faqs = [
  {
    question: "Is Shortli free?",
    answer:
      "Yes. Shortli is free to use: create an account and start shortening links right away.",
  },
  {
    question: "Do I need an account to create a short link?",
    answer:
      "Yes. Links are created from your account, so everything you shorten shows up together in your dashboard. Anyone with a short link can open it without signing in.",
  },
  {
    question: "Can I choose my own short code?",
    answer:
      "Yes. When you create a link you can supply a custom alias of exactly 6 characters: letters, digits, a dash, or an underscore. If someone already took it, you will get a conflict response and can pick another.",
  },
  {
    question: "What is the title field for?",
    answer:
      "The title is an optional label you give a link when creating it. It shows in your dashboard in place of the raw long URL, so a list of links stays readable.",
  },
  {
    question: "Can a short link expire?",
    answer:
      "Yes. You can set an optional expiry date on a link. Once that moment passes, opening the short link returns a not-found response instead of redirecting.",
  },
  {
    question: "What happens when someone clicks my short link?",
    answer:
      "They are redirected straight to the long URL it points to. No interstitial page, no countdown, no extra clicks.",
  },
];

const LandingPage = () => {
  return (
    <div className="space-y-20 py-10">
      {/* Hero */}
      <section className="grid grid-cols-1 items-center gap-12 lg:grid-cols-2 lg:gap-16">
        <div>
          <h1 className="mt-6 font-display text-[clamp(2.25rem,9vw,4rem)] uppercase leading-none">
            Long links
            <span className="inline-block bg-black px-3 text-white">in.</span>
            <br />
            Short links
            <br />
            <span className="inline-block bg-black px-3 text-white">out.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed">
            Shortli turns long, ugly URLs into short links you can actually
            share. Add a title, claim a custom alias, or set an expiry date.
            That is the whole product.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link to="/auth" className={primaryButtonClass}>
              Shorten a link
            </Link>
            <Link to="/dashboard" className={secondaryButtonClass}>
              View dashboard
            </Link>
          </div>
          <p className="mt-8 flex flex-wrap items-center gap-x-4 gap-y-2 font-mono text-xs uppercase tracking-[0.15em]">
            <span>6-char codes</span>
            <span aria-hidden="true" className="inline-block size-2 bg-black" />
            <span>Custom aliases</span>
            <span aria-hidden="true" className="inline-block size-2 bg-black" />
            <span>Titles + expiry</span>
          </p>
        </div>

        <div className="border-[5px] border-black bg-white">
          <div className="flex items-center justify-between border-b-[3px] border-black px-5 py-3">
            <span className="font-display text-sm uppercase tracking-wide">
              Example link
            </span>
            <span className="font-mono text-xs uppercase tracking-[0.2em]">
              Before / after
            </span>
          </div>
          <dl>
            <div className="border-b-[3px] border-black px-5 py-4">
              <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                Long url
              </dt>
              <dd className="mt-2 break-all font-mono text-sm leading-relaxed">
                https://example.com/products/very-long-product-name-12345
              </dd>
            </div>
            <div className="border-b-[3px] border-black px-5 py-4">
              <dt className="font-mono text-xs uppercase tracking-[0.2em]">
                Short code
              </dt>
              <dd className="mt-2 font-display text-3xl uppercase leading-none">
                /abc123
              </dd>
            </div>
            <div className="flex gap-8 border-b-[3px] border-black px-5 py-4">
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
          <p className="bg-black px-5 py-3 font-mono text-xs uppercase tracking-[0.15em] text-white">
            Clicks redirect instantly. No account needed to visit.
          </p>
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
            title="Built for links that travel."
          />
          <p className="mt-6 max-w-md leading-relaxed">
            No ads between the click and the destination. No tracking pages.
            Just a short link that keeps working until you decide otherwise.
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
          No ads. No interstitials.
        </p>
        <h2 className="mt-4 font-display text-5xl uppercase leading-[1.05] sm:text-6xl">
          Make it short.
        </h2>
        <p className="mt-5 max-w-xl text-lg leading-relaxed">
          Create an account, paste a link, and share the short version. Takes
          less time than reading this sentence.
        </p>
        <Link
          to="/auth"
          className="mt-8 inline-flex items-center justify-center border-[3px] border-white bg-white px-6 py-3 text-sm font-semibold uppercase tracking-[0.15em] text-black hover:bg-black hover:text-white active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF]"
        >
          Create your first link
        </Link>
      </section>
    </div>
  );
};

export default LandingPage;
