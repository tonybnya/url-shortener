import { Csv01Icon, FileBracesIcon, Pdf01Icon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import {
  datedFilename,
  downloadExport,
  fetchExportJson,
  getAdminStats,
  getShortUrl,
} from "../lib/api";
import { focusClass } from "../lib/classes";

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

const exportIcons = {
  csv: Csv01Icon,
  json: FileBracesIcon,
  pdf: Pdf01Icon,
};

function DayChart({ title, data }) {
  const max = Math.max(1, ...data.map((day) => day.count));
  return (
    <div className="border-[3px] border-black bg-white p-5">
      <h3 className="font-display text-lg uppercase leading-none">{title}</h3>
      <div
        className="mt-4 flex h-40 items-stretch gap-1"
        role="img"
        aria-label={`${title}, last 14 days: ${data
          .map((day) => `${day.date} ${day.count}`)
          .join(", ")}`}
      >
        {data.map((day) => (
          <div
            key={day.date}
            title={`${day.date}: ${day.count}`}
            className="flex min-w-0 flex-1 flex-col items-center justify-end gap-1"
          >
            <span className="font-mono text-[10px] leading-none">
              {day.count || ""}
            </span>
            <div
              className="w-full bg-black"
              style={{
                height: `${(day.count / max) * 100}%`,
                minHeight: day.count ? 4 : 2,
                opacity: day.count ? 1 : 0.2,
              }}
            />
          </div>
        ))}
      </div>
      <div className="mt-2 flex gap-1" aria-hidden="true">
        {data.map((day, index) => (
          <span
            key={day.date}
            className="min-w-0 flex-1 overflow-hidden text-center font-mono text-[9px] leading-none"
          >
            {index % 2 === 0 || index === data.length - 1
              ? day.date.slice(5)
              : ""}
          </span>
        ))}
      </div>
      <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.15em]">
        Last 14 days
      </p>
    </div>
  );
}

const AdminPanel = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [exporting, setExporting] = useState(null);
  const [activeTab, setActiveTab] = useState("top-users");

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

  const handleExport = async (format) => {
    setError(null);
    setExporting(format);
    try {
      const filename = datedFilename(
        format === "pdf" ? "shortli-report" : "shortli-export",
        format,
      );
      if (format === "pdf") {
        const data = await fetchExportJson(
          "/api/v1/admin/export-data?format=json",
        );
        const { buildAdminPdf } = await import("../lib/pdf");
        (await buildAdminPdf(stats, data)).save(filename);
      } else {
        await downloadExport(
          `/api/v1/admin/export-data?format=${format}`,
          filename,
        );
      }
      toast.success("Export downloaded", { description: filename });
    } catch (err) {
      setError(err.message);
      toast.error("Could not export data", { description: err.message });
    } finally {
      setExporting(null);
    }
  };

  const tiles = stats
    ? [
        ["Total users", stats.total_users],
        ["Total urls", stats.total_links],
        ["Custom aliases", stats.custom_alias_links],
        ["Expiring urls", stats.expiring_links],
        ["Expired urls", stats.expired_links_total],
        ["Urls last 7 days", stats.links_last_7_days],
        ["Users last 7 days", stats.users_last_7_days],
        ["Deleted urls", stats.deleted_links_total],
        ["Deleted last 7 days", stats.deleted_links_last_7_days],
        ["Deleted users", stats.deleted_users_total],
        ["Deleted users last 7 days", stats.deleted_users_last_7_days],
      ]
    : [];

  const listTabs = [
    ["top-users", "Top users"],
    ["recent-urls", "Recent urls"],
    ["recent-deletions", "Recent deletions"],
    ["recent-user-deletions", "Recent user deletions"],
  ];

  return (
    <section className="py-10">
      <h1 className="font-display text-5xl uppercase leading-none">
        Analytics.
      </h1>
      <p className="mt-3 font-mono text-sm uppercase tracking-[0.15em]">
        All users and urls across Shortli
      </p>

      <div className="mt-6 flex flex-wrap gap-2">
        {["csv", "json", "pdf"].map((format) => (
          <button
            key={format}
            type="button"
            onClick={() => handleExport(format)}
            disabled={exporting !== null || (format === "pdf" && !stats)}
            aria-label={`Export all data as ${format.toUpperCase()}`}
            className={`inline-flex shrink-0 cursor-pointer items-center border-[3px] border-black bg-white px-3 py-2 hover:bg-black hover:text-white active:border-[5px] disabled:cursor-not-allowed ${focusClass}`}
          >
            {exporting === format ? (
              <Spinner size={14} />
            ) : (
              <HugeiconsIcon
                icon={exportIcons[format]}
                size={16}
                strokeWidth={2}
                aria-hidden="true"
              />
            )}
          </button>
        ))}
      </div>

      <ErrorMessage className="mt-6">{error}</ErrorMessage>

      {loading ? (
        <p
          role="status"
          className="mt-8 flex items-center justify-center gap-3 border-[3px] border-black bg-white px-4 py-3 font-mono text-sm"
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

            <div className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
              <DayChart
                title="Urls created per day"
                data={stats.links_by_day}
              />
              <DayChart
                title="Urls expired per day"
                data={stats.expirations_by_day}
              />
              <DayChart
                title="Urls deleted per day"
                data={stats.deletions_by_day}
              />
              <DayChart
                title="Users deleted per day"
                data={stats.user_deletions_by_day}
              />
            </div>

            <div
              className="mt-12 flex flex-wrap gap-2"
              role="tablist"
              aria-label="Admin lists"
            >
              {listTabs.map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  role="tab"
                  id={`tab-${id}`}
                  aria-selected={activeTab === id}
                  aria-controls={`panel-${id}`}
                  onClick={() => setActiveTab(id)}
                  className={`inline-flex cursor-pointer items-center border-[3px] border-black px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white active:border-[5px] ${activeTab === id ? "bg-black text-white" : "bg-white"} ${focusClass}`}
                >
                  {label}
                </button>
              ))}
            </div>

            {activeTab === "top-users" && (
              <div
                role="tabpanel"
                id="panel-top-users"
                aria-labelledby="tab-top-users"
              >
            {stats.top_users.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No users yet.
              </p>
            ) : (
              <ul className="mt-6 border-[3px] border-black bg-white">
                {stats.top_users.map((entry) => (
                  <li
                    key={entry.username}
                    className="border-b-[3px] border-black p-5 last:border-b-0"
                  >
                    <div className="flex items-baseline justify-between gap-4">
                      <span className="min-w-0 truncate font-display text-lg uppercase leading-none">
                        {entry.username}
                      </span>
                      <span className="shrink-0 font-mono text-sm">
                        {entry.link_count}{" "}
                        {entry.link_count === 1 ? "url" : "urls"}
                      </span>
                    </div>
                    <div className="mt-3 h-4 border-[3px] border-black">
                      <div
                        className="h-full bg-black"
                        style={{
                          width: `${(entry.link_count / (stats.top_users[0]?.link_count || 1)) * 100}%`,
                        }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            )}
              </div>
            )}

            {activeTab === "recent-urls" && (
              <div
                role="tabpanel"
                id="panel-recent-urls"
                aria-labelledby="tab-recent-urls"
              >
            {stats.recent_links.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No urls yet.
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
              </div>
            )}

            {activeTab === "recent-deletions" && (
              <div
                role="tabpanel"
                id="panel-recent-deletions"
                aria-labelledby="tab-recent-deletions"
              >
            {stats.recent_deletions.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No deletions recorded yet.
              </p>
            ) : (
              <ul className="mt-6 border-[3px] border-black bg-white">
                {stats.recent_deletions.map((link) => (
                  <li
                    key={`${link.short_code}-${link.deleted_at}`}
                    className="border-b-[3px] border-black p-5 last:border-b-0"
                  >
                    <p className="font-display text-lg uppercase leading-none">
                      {link.title || link.short_code}
                    </p>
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
                        Deleted {dateFormat.format(new Date(link.deleted_at))}
                      </span>
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        Created{" "}
                        {dateFormat.format(new Date(link.url_created_at))}
                      </span>
                      {link.was_custom_alias && (
                        <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                          Custom alias
                        </span>
                      )}
                    </p>
                  </li>
                ))}
              </ul>
            )}
              </div>
            )}

            {activeTab === "recent-user-deletions" && (
              <div
                role="tabpanel"
                id="panel-recent-user-deletions"
                aria-labelledby="tab-recent-user-deletions"
              >
            {stats.recent_user_deletions.length === 0 ? (
              <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
                No user deletions recorded yet.
              </p>
            ) : (
              <ul className="mt-6 border-[3px] border-black bg-white">
                {stats.recent_user_deletions.map((deletedUser) => (
                  <li
                    key={`${deletedUser.username}-${deletedUser.deleted_at}`}
                    className="border-b-[3px] border-black p-5 last:border-b-0"
                  >
                    <p className="font-display text-lg uppercase leading-none">
                      {deletedUser.username}
                    </p>
                    <p className="mt-3 flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.15em] sm:text-[11px]">
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        Deleted{" "}
                        {dateFormat.format(new Date(deletedUser.deleted_at))}
                      </span>
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        Account created{" "}
                        {dateFormat.format(
                          new Date(deletedUser.user_created_at),
                        )}
                      </span>
                    </p>
                  </li>
                ))}
              </ul>
            )}
              </div>
            )}
          </>
        )
      )}
    </section>
  );
};

export default AdminPanel;
