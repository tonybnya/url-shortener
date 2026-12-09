import { ArrowUp01Icon, CopyrightIcon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { Link } from "react-router-dom";

import logoUrl from "../assets/logo.svg";

const footerLinkClass =
  "w-fit px-2 py-1 text-sm font-semibold uppercase tracking-[0.15em] hover:bg-white hover:text-black focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]";

export function Footer() {
  return (
    <footer className="border-t-[5px] border-black bg-black text-white">
      <div className="mx-auto w-full max-w-6xl px-4 sm:px-6">
        <div className="flex flex-col gap-8 py-10 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <Link
              to="/"
              className="inline-flex items-center gap-3 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
            >
              <span className="inline-flex border-[3px] border-white bg-white p-1">
                <img
                  src={logoUrl}
                  alt=""
                  aria-hidden="true"
                  className="size-8"
                />
              </span>
              <span className="font-display text-xl uppercase leading-none tracking-wide">
                SHORTLI
              </span>
              <span className="sr-only">SHORTLI - home</span>
            </Link>
            <p className="mt-4 max-w-xs font-mono text-sm leading-relaxed">
              Paste a long link. Get a short one.
            </p>
          </div>

          <nav aria-label="Footer" className="flex flex-col items-start gap-1">
            <p className="px-2 pb-2 font-display text-sm uppercase tracking-wide">
              Menu
            </p>
            <Link to="/" className={footerLinkClass}>
              Home
            </Link>
            <Link to="/dashboard" className={footerLinkClass}>
              Dashboard
            </Link>
            <Link to="/auth" className={footerLinkClass}>
              Log in
            </Link>
          </nav>
        </div>

        <div className="flex flex-col gap-3 border-t-[3px] border-white py-4 font-mono text-xs sm:flex-row sm:items-center sm:justify-between">
          <p className="inline-flex items-center gap-1.5">
            <HugeiconsIcon
              icon={CopyrightIcon}
              size={14}
              strokeWidth={2}
              aria-hidden="true"
            />
            <span>
              {new Date().getFullYear()} SHORTLI
            </span>
          </p>
          <a
            href="#top"
            aria-label="Back to top"
            className="inline-flex w-fit items-center px-2 py-1 uppercase hover:bg-white hover:text-black focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
          >
            <HugeiconsIcon
              icon={ArrowUp01Icon}
              size={18}
              strokeWidth={2}
              aria-hidden="true"
            />
          </a>
        </div>
      </div>
    </footer>
  );
}
