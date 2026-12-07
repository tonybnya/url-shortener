import { Link, useLocation } from "react-router-dom";

import { primaryButtonClass, secondaryButtonClass } from "../lib/classes";

const NotFoundPage = () => {
  const location = useLocation();

  return (
    <section className="mx-auto flex max-w-3xl flex-col items-start py-12">
      <p className="border-[3px] border-black bg-white px-3 py-1 font-mono text-xs uppercase tracking-[0.2em]">
        Error 404
      </p>

      <h1
        aria-label="Error 404: page not found"
        className="mt-6 font-display text-[clamp(5rem,16vw,10rem)] leading-none"
      >
        <span aria-hidden="true">4</span>
        <span
          aria-hidden="true"
          className="[-webkit-text-stroke:3px_#000] text-transparent"
        >
          0
        </span>
        <span aria-hidden="true">4</span>
      </h1>

      <p className="mt-6 font-display text-3xl uppercase leading-[1.1] sm:text-4xl">
        This url went nowhere.
      </p>

      <p className="mt-4 max-w-xl text-lg leading-relaxed">
        The page or short code you were looking for is not here. It may have
        been moved, deleted, or never existed in the first place.
      </p>

      <p className="mt-8 w-full font-mono text-xs uppercase tracking-[0.2em] sm:w-auto">
        You asked for
      </p>
      <p className="mt-2 w-full overflow-hidden border-[3px] border-black bg-white px-4 py-3 font-mono text-sm leading-relaxed sm:w-auto">
        <span className="break-all">{location.pathname}</span>
      </p>

      <div className="mt-10 flex flex-wrap gap-4">
        <Link to="/" className={primaryButtonClass}>
          Go home
        </Link>
        <Link to="/dashboard" className={secondaryButtonClass}>
          Go to dashboard
        </Link>
      </div>
    </section>
  );
};

export default NotFoundPage;
