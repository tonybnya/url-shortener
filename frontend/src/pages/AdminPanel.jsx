import { useEffect, useState } from "react";

import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { getAdminStats, getShortUrl } from "../lib/api";

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

const AdminPanel = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    getAdminStats()
      .then((data) => {
        if (!cancelled) {
          setStats(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const tiles = stats
    ? [
        ["Total users", stats.total_users],
        ["Total links", stats.total_links],
        ["Custom aliases", stats.custom_alias_links],
        ["Expiring links", stats.expiring_links],
        ["Links last 7 days", stats.links_last_7_days],
        ["Users last 7 days", stats.users_last_7_days],
      ]
    : [];

  return (
    <section className="py-10">
      <h1 className="font-display text-5xl uppercase leading-none">
        Analytics.
      </h1>
      <p className="mt-3 font-mono text-sm uppercase tracking-[0.15em]">
        All users and links across Shortli
      </p>

      <ErrorMessage className="mt-6">{error}</ErrorMessage>

      {loading ? (
        <p
          role="status"
          className="mt-8 flex items-center gap-3 border-[3px] border-black bg-white px-4 py-3 font-mono text-sm"
        >
          <Spinner size={16} />
          Loading analytics...
        </p>
      ) : (
        stats && (
          <>
            <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-3">
              {tiles.map(([label, value]) => (
                <div
                  key={label}
                  className="border-[3px] border-black bg-white p-5"
                >
                  <p className="font-display text-4xl leading-none">{value}</p>
                  <p className="mt-3 font-mono text-xs uppercase tracking-[0.15em]">
                    {label}
                  </p>
                </div>
              ))}
            </div>

            <h2 className="mt-12 border-b-[3px] border-black pb-3 font-display text-2xl uppercase leading-none">
              Top users
            </h2>
            {stats.top_users.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No users yet.
              </p>
            ) : (
              <ul className="mt-6 border-[3px] border-black bg-white">
                {stats.top_users.map((entry) => (
                  <li
                    key={entry.username}
                    className="flex items-baseline justify-between gap-4 border-b-[3px] border-black p-5 last:border-b-0"
                  >
                    <span className="min-w-0 truncate font-display text-lg uppercase leading-none">
                      {entry.username}
                    </span>
                    <span className="shrink-0 font-mono text-sm">
                      {entry.link_count}{" "}
                      {entry.link_count === 1 ? "link" : "links"}
                    </span>
                  </li>
                ))}
              </ul>
            )}

            <h2 className="mt-12 border-b-[3px] border-black pb-3 font-display text-2xl uppercase leading-none">
              Recent links
            </h2>
            {stats.recent_links.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No links yet.
              </p>
            ) : (
              <ul className="mt-6 border-[3px] border-black bg-white">
                {stats.recent_links.map((link) => (
                  <li
                    key={link.short_code}
                    className="border-b-[3px] border-black p-5 last:border-b-0"
                  >
                    <a
                      href={getShortUrl(link.short_code)}
                      target="_blank"
                      rel="noreferrer"
                      className="font-display text-lg uppercase leading-none underline decoration-[3px] underline-offset-4"
                    >
                      {link.title || link.short_code}
                    </a>
                    <p
                      title={link.long_url}
                      className="mt-2 truncate font-mono text-xs"
                    >
                      {link.long_url}
                    </p>
                    <p className="mt-3 flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.15em] sm:text-[11px]">
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        By {link.username}
                      </span>
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        Created {dateFormat.format(new Date(link.created_at))}
                      </span>
                      {link.is_custom_alias && (
                        <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                          Custom alias
                        </span>
                      )}
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        {link.expires_at ? "Expiring" : "Never expires"}
                      </span>
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </>
        )
      )}
    </section>
  );
};

export default AdminPanel;
