import { Link, NavLink } from "react-router-dom";

import logoUrl from "../assets/logo.svg";

const navLinkClass = ({ isActive }) =>
  [
    "px-2 py-2 text-xs font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF] sm:px-3 sm:text-sm",
    isActive ? "bg-black text-white" : "text-black",
  ].join(" ");

export function Header() {
  return (
    <header
      id="top"
      className="sticky top-0 z-50 border-b-[3px] border-black bg-white"
    >
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between gap-2 px-4 py-3 sm:gap-4 sm:px-6">
        <Link
          to="/"
          className="group inline-flex items-center gap-3 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#0000FF]"
        >
          <span className="inline-flex border-[3px] border-black bg-white p-1 group-hover:bg-black">
            <img
              src={logoUrl}
              alt=""
              aria-hidden="true"
              className="size-8 group-hover:invert"
            />
          </span>
          <span
            aria-hidden="true"
            className="hidden font-display text-lg uppercase leading-none tracking-wide sm:inline"
          >
            Url Shortener
          </span>
          <span className="sr-only">Url Shortener - home</span>
        </Link>

        <div className="flex items-center gap-2 sm:gap-4">
          <nav aria-label="Primary" className="flex items-center">
            <NavLink to="/" end className={navLinkClass}>
              Home
            </NavLink>
            <NavLink to="/dashboard" className={navLinkClass}>
              Dashboard
            </NavLink>
          </nav>
          <Link
            to="/auth"
            className="border-[3px] border-black bg-black px-3 py-2 text-xs font-semibold uppercase tracking-[0.15em] text-white hover:bg-white hover:text-black active:border-[5px] focus-visible:outline-2 focus-visible:outline-[#0000FF] sm:px-4 sm:text-sm"
          >
            Log in
          </Link>
        </div>
      </div>
    </header>
  );
}
