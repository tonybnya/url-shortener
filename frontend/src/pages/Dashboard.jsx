import {
  Cancel01Icon,
  Copy01Icon,
  CopyCheckIcon,
  Csv01Icon,
  Delete01Icon,
  Download01Icon,
  FileBracesIcon,
  Pdf01Icon,
  QrCode01Icon,
  Share01Icon,
  Tick02Icon,
} from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useRef, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { toast } from "sonner";

import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import {
  changePassword,
  createUrl,
  datedFilename,
  deleteUrl,
  downloadExport,
  fetchExportJson,
  getShortUrl,
  listUrls,
  previewUrl,
} from "../lib/api";
import {
  focusClass,
  inputClass,
  primaryButtonClass,
  secondaryButtonClass,
} from "../lib/classes";

const PAGE_SIZE = 5;

const iconButtonClass = `inline-flex shrink-0 cursor-pointer items-center border-[3px] border-black px-3 py-2 active:border-[5px] ${focusClass}`;

const exportIcons = {
  csv: Csv01Icon,
  json: FileBracesIcon,
  pdf: Pdf01Icon,
};

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });
const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

// Page numbers to render, with "gap-N" markers where an ellipsis goes.
function pageNumbers(current, totalPages) {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, index) => index + 1);
  }

  const visible = [
    ...new Set([1, current - 1, current, current + 1, totalPages]),
  ]
    .filter((page) => page >= 1 && page <= totalPages)
    .sort((a, b) => a - b);

  return visible.flatMap((page, index) => {
    const previous = visible[index - 1];
    return previous !== undefined && page - previous > 1
      ? [`gap-${page}`, page]
      : [page];
  });
}

const Dashboard = () => {
  const [urls, setUrls] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [reloadKey, setReloadKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState(null);
  const [longUrl, setLongUrl] = useState("");
  const [title, setTitle] = useState("");
  const [alias, setAlias] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [copiedCode, setCopiedCode] = useState(null);
  const [qrCode, setQrCode] = useState(null);
  const [confirmCode, setConfirmCode] = useState(null);
  const [deletingCode, setDeletingCode] = useState(null);
  const [exporting, setExporting] = useState(null);
  const [searchInput, setSearchInput] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [preview, setPreview] = useState(null);
  const [previewFor, setPreviewFor] = useState("");
  const [previewLoading, setPreviewLoading] = useState(false);
  const [kindFilter, setKindFilter] = useState("all");
  const [expiryFilter, setExpiryFilter] = useState("all");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [changingPassword, setChangingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState(null);
  const [passwordOpen, setPasswordOpen] = useState(false);
  const listTop = useRef(null);
  const qrSvgRef = useRef(null);

  useEffect(() => {
    if (!passwordOpen) {
      return;
    }
    const onKeyDown = (event) => {
      if (event.key === "Escape" && !changingPassword) {
        setPasswordOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [passwordOpen, changingPassword]);

  // Debounce typing so each keystroke does not hit the API. Applying the
  // query also resets to the first page of results.
  useEffect(() => {
    const id = setTimeout(() => {
      setDebouncedQuery(searchInput.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(id);
  }, [searchInput]);

  useEffect(() => {
    let cancelled = false;
    listUrls({
      limit: PAGE_SIZE,
      offset: (page - 1) * PAGE_SIZE,
      q: debouncedQuery,
      kind: kindFilter,
      expiry: expiryFilter,
    })
      .then((data) => {
        if (cancelled) {
          return;
        }
        const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
        if (page > totalPages) {
          setPage(totalPages);
          return;
        }
        setUrls(data.items ?? []);
        setTotal(data.total ?? 0);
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
  }, [page, reloadKey, debouncedQuery, kindFilter, expiryFilter]);

  const goToPage = (next) => {
    if (next === page) {
      return;
    }
    setPage(next);
    setLoading(true);
    setError(null);
    listTop.current?.scrollIntoView({ block: "start" });
  };

  const handleLongUrlChange = (event) => {
    const value = event.target.value;
    setLongUrl(value);
    if (value.trim() !== previewFor) {
      setPreview(null);
    }
  };

  const handleLongUrlBlur = async () => {
    const value = longUrl.trim();
    if (!value || value === previewFor) {
      return;
    }
    setPreviewFor(value);
    setPreviewLoading(true);
    const result = await previewUrl(value);
    setPreviewLoading(false);
    if (!result) {
      return;
    }
    const hasContent =
      result.title ||
      result.description ||
      result.tags?.length ||
      result.alias_suggestions?.length;
    if (!hasContent && result.reachable !== false) {
      return;
    }
    setPreview(result);
    if (result.title && !title.trim()) {
      setTitle(result.title);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);

    if (
      preview &&
      previewFor === longUrl.trim() &&
      preview.reachable === false
    ) {
      setError("This long url does not work. Check it and try again.");
      return;
    }

    const expires = expiresAt ? new Date(expiresAt) : null;
    if (expires && expires <= new Date()) {
      setError("Expiry date must be in the future.");
      return;
    }

    setCreating(true);
    try {
      const { url: created, reused } = await createUrl({
        long_url: longUrl.trim(),
        title: title.trim() || undefined,
        custom_alias: alias.trim() || undefined,
        expires_at: expires ? expires.toISOString() : undefined,
      });
      toast.success(reused ? "Url already exists" : "Url shortened", {
        description: getShortUrl(created.short_code),
      });
      setLongUrl("");
      setPreview(null);
      setPreviewFor("");
      setTitle("");
      setAlias("");
      setExpiresAt("");
      setPage(1);
      setLoading(true);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  };

  const handleChangePassword = async (event) => {
    event.preventDefault();
    setPasswordError(null);

    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError("New password must be at least 8 characters.");
      return;
    }

    setChangingPassword(true);
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      toast.success("Password changed", {
        description: "Use your new password next time you log in.",
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordOpen(false);
    } catch (err) {
      setPasswordError(err.message);
      toast.error("Could not change password", { description: err.message });
    } finally {
      setChangingPassword(false);
    }
  };

  const handleCopy = async (shortCode) => {
    try {
      await navigator.clipboard.writeText(getShortUrl(shortCode));
      setCopiedCode(shortCode);
      setTimeout(() => {
        setCopiedCode((current) => (current === shortCode ? null : current));
      }, 2000);
    } catch {
      setError(
        "Could not copy the url. Copy it from the address bar instead.",
      );
    }
  };

  const handleShare = async (url) => {
    const shortUrl = getShortUrl(url.short_code);
    if (navigator.share) {
      try {
        await navigator.share({
          title: url.title || shortUrl,
          text: url.title || shortUrl,
          url: shortUrl,
        });
        return;
      } catch (err) {
        if (err?.name === "AbortError") {
          return;
        }
      }
    }
    try {
      await navigator.clipboard.writeText(shortUrl);
      toast.success("Url copied", {
        description: "Share it anywhere. " + shortUrl,
      });
    } catch {
      setError(
        "Could not copy the url. Copy it from the address bar instead.",
      );
    }
  };

  const handleDownloadQr = async (url) => {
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
      ctx.drawImage(
        img,
        quietZone,
        quietZone,
        size - quietZone * 2,
        size - quietZone * 2,
      );

      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, "image/png"),
      );
      if (!blob) {
        throw new Error("Could not generate the QR image");
      }
      const filename = `${url.short_code}-qrcode.png`;
      const pngUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = pngUrl;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(pngUrl);
      toast.success("QR code downloaded", { description: filename });
    } catch {
      setError("Could not download the QR code. Try again later.");
      toast.error("Could not download the QR code");
    }
  };

  const handleDelete = async (shortCode) => {
    setError(null);
    setDeletingCode(shortCode);
    try {
      await deleteUrl(shortCode);
      toast.success("Url deleted", {
        description: getShortUrl(shortCode),
      });
      setConfirmCode(null);
      setQrCode((current) => (current === shortCode ? null : current));
      setCopiedCode((current) => (current === shortCode ? null : current));
      setLoading(true);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setError(err.message);
      // The banner sits at the top of the page; toast so the failure is
      // visible next to the row the user just clicked.
      toast.error("Could not delete the url", { description: err.message });
    } finally {
      setDeletingCode(null);
    }
  };

  const handleExport = async (format) => {
    setError(null);
    setExporting(format);
    try {
      const filename = datedFilename("my-urls", format);
      if (format === "pdf") {
        const urls = await fetchExportJson(
          "/api/v1/urls/export-data?format=json",
        );
        const { buildUserUrlsPdf } = await import("../lib/pdf");
        (await buildUserUrlsPdf(urls)).save(filename);
      } else {
        await downloadExport(
          `/api/v1/urls/export-data?format=${format}`,
          filename,
        );
      }
      toast.success("Export downloaded", { description: filename });
    } catch (err) {
      setError(err.message);
      toast.error("Could not export your urls", { description: err.message });
    } finally {
      setExporting(null);
    }
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);

  const filtersActive =
    debouncedQuery !== "" || kindFilter !== "all" || expiryFilter !== "all";

  const clearFilters = () => {
    setSearchInput("");
    setDebouncedQuery("");
    setKindFilter("all");
    setExpiryFilter("all");
    setPage(1);
    setLoading(true);
  };

  return (
    <section className="py-10">
      <h1 className="font-display text-5xl uppercase leading-none">
        Your urls.
      </h1>
      <p className="mt-3 font-mono text-sm uppercase tracking-[0.15em]">
        {filtersActive ? `${total} matching` : `${total} saved`}
      </p>

      <ErrorMessage className="mt-6">{error}</ErrorMessage>

      <form
        onSubmit={handleSubmit}
        className="mt-8 border-[3px] border-black bg-white p-6"
      >
        <h2 className="font-display text-2xl uppercase leading-none">
          Shorten a url
        </h2>

        <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label
              htmlFor="longUrl"
              className="font-display text-sm uppercase leading-none"
            >
              Long url
            </label>
            <input
              id="longUrl"
              name="longUrl"
              type="url"
              required
              maxLength={2048}
              value={longUrl}
              onChange={handleLongUrlChange}
              onBlur={handleLongUrlBlur}
              placeholder="https://example.com/very/long/path"
              className={inputClass}
            />
            {(previewLoading || preview) && (
              <div className="mt-2 border-[3px] border-black bg-white px-3 py-2">
                {previewLoading ? (
                  <p className="flex items-center gap-2 font-mono text-xs">
                    <Spinner size={12} />
                    Fetching title...
                  </p>
                ) : (
                  <>
                    {preview.reachable === false && (
                      <p className="font-mono text-xs font-bold text-[#FF0000]">
                        This url does not seem to work
                        {preview.http_status
                          ? ` (${preview.http_status})`
                          : ""}
                        . Check the address and try again.
                      </p>
                    )}
                    {preview.description && (
                      <p className="font-mono text-xs">{preview.description}</p>
                    )}
                    {preview.tags?.length > 0 && (
                      <p className="mt-1 flex flex-wrap gap-1">
                        {preview.tags.map((tag) => (
                          <span
                            key={tag}
                            className="bg-black px-2 py-0.5 font-mono text-[10px] uppercase text-white"
                          >
                            {tag}
                          </span>
                        ))}
                      </p>
                    )}
                  </>
                )}
              </div>
            )}
          </div>

          <div>
            <label
              htmlFor="title"
              className="font-display text-sm uppercase leading-none"
            >
              Title (optional)
            </label>
            <input
              id="title"
              name="title"
              type="text"
              maxLength={100}
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Summer sale page"
              className={inputClass}
            />
          </div>

          <div>
            <label
              htmlFor="alias"
              className="font-display text-sm uppercase leading-none"
            >
              Custom alias (optional)
            </label>
            <input
              id="alias"
              name="alias"
              type="text"
              minLength={6}
              maxLength={6}
              pattern="[A-Za-z0-9_\-]{6}"
              title="Exactly 6 letters, digits, dashes, or underscores"
              value={alias}
              onChange={(event) => setAlias(event.target.value)}
              placeholder="myurl1"
              className={inputClass}
            />
            {preview?.alias_suggestions?.length > 0 && (
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs uppercase tracking-[0.15em]">
                  Suggested:
                </span>
                {preview.alias_suggestions.map((code) => (
                  <button
                    key={code}
                    type="button"
                    onClick={() => setAlias(code)}
                    aria-label={`Use suggested alias ${code}`}
                    className={`border-[3px] cursor-pointer border-black bg-white px-2 py-1 font-mono text-xs hover:bg-black hover:text-white ${focusClass}`}
                  >
                    {code}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="sm:col-span-2">
            <label
              htmlFor="expiresAt"
              className="font-display text-sm uppercase leading-none"
            >
              Expires at (optional)
            </label>
            <input
              id="expiresAt"
              name="expiresAt"
              type="datetime-local"
              value={expiresAt}
              onChange={(event) => setExpiresAt(event.target.value)}
              className={inputClass}
            />
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-4">
          <button
            type="submit"
            disabled={creating}
            className={`${primaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
          >
            {creating ? (
              <span className="inline-flex items-center gap-2">
                <Spinner size={14} />
                Creating...
              </span>
            ) : (
              "Create url"
            )}
          </button>
          <p className="font-mono text-xs">
            Alias: 6 letters, digits, dash, or underscore. Re-submitting the
            same url returns the existing url.
          </p>
        </div>
      </form>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-[3px] border-black bg-white p-6">
        <h2 className="font-display text-2xl uppercase leading-none">
          Account
        </h2>
        <button
          type="button"
          onClick={() => {
            setPasswordError(null);
            setPasswordOpen(true);
          }}
          className={`${secondaryButtonClass} cursor-pointer`}
        >
          Change password
        </button>
      </div>

      {passwordOpen && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 px-4"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !changingPassword) {
              setPasswordOpen(false);
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="change-password-heading"
            className="w-full max-w-md border-[3px] border-black bg-white p-6 text-black shadow-none"
          >
            <h2
              id="change-password-heading"
              className="font-display text-2xl uppercase leading-none"
            >
              Change password
            </h2>
            <form onSubmit={handleChangePassword} className="mt-6">
              <div className="grid grid-cols-1 gap-5">
                <div>
                  <label
                    htmlFor="currentPassword"
                    className="font-display text-sm uppercase leading-none"
                  >
                    Current password
                  </label>
                  <input
                    id="currentPassword"
                    name="currentPassword"
                    type="password"
                    required
                    maxLength={128}
                    autoComplete="current-password"
                    value={currentPassword}
                    onChange={(event) =>
                      setCurrentPassword(event.target.value)
                    }
                    className={inputClass}
                  />
                </div>
                <div>
                  <label
                    htmlFor="newPassword"
                    className="font-display text-sm uppercase leading-none"
                  >
                    New password
                  </label>
                  <input
                    id="newPassword"
                    name="newPassword"
                    type="password"
                    required
                    minLength={8}
                    maxLength={128}
                    autoComplete="new-password"
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
                    className={inputClass}
                  />
                </div>
                <div>
                  <label
                    htmlFor="confirmPassword"
                    className="font-display text-sm uppercase leading-none"
                  >
                    Confirm new password
                  </label>
                  <input
                    id="confirmPassword"
                    name="confirmPassword"
                    type="password"
                    required
                    minLength={8}
                    maxLength={128}
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(event) =>
                      setConfirmPassword(event.target.value)
                    }
                    className={inputClass}
                  />
                </div>
              </div>

              <ErrorMessage className="mt-4">{passwordError}</ErrorMessage>

              <div className="mt-6 flex flex-wrap items-center justify-end gap-2">
                <button
                  type="button"
                  disabled={changingPassword}
                  onClick={() => setPasswordOpen(false)}
                  className={`${secondaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={changingPassword}
                  className={`${primaryButtonClass} cursor-pointer disabled:cursor-not-allowed disabled:border-[#CCCCCC] disabled:bg-[#F5F5F5] disabled:text-black`}
                >
                  {changingPassword ? (
                    <span className="inline-flex items-center gap-2">
                      <Spinner size={14} />
                      Changing...
                    </span>
                  ) : (
                    "Change password"
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="mt-8 border-[3px] border-black bg-white p-6">
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-[1fr_12rem_12rem]">
          <div>
            <label
              htmlFor="search"
              className="font-display text-sm uppercase leading-none"
            >
              Search
            </label>
            <input
              id="search"
              name="search"
              type="search"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Title, url, or code"
              className={inputClass}
            />
          </div>

          <div>
            <label
              htmlFor="kindFilter"
              className="font-display text-sm uppercase leading-none"
            >
              Url type
            </label>
            <select
              id="kindFilter"
              name="kindFilter"
              value={kindFilter}
              onChange={(event) => {
                setKindFilter(event.target.value);
                setPage(1);
                setLoading(true);
              }}
              className={inputClass}
            >
              <option value="all">All urls</option>
              <option value="custom">Custom alias</option>
              <option value="standard">Standard</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="expiryFilter"
              className="font-display text-sm uppercase leading-none"
            >
              Expiry
            </label>
            <select
              id="expiryFilter"
              name="expiryFilter"
              value={expiryFilter}
              onChange={(event) => {
                setExpiryFilter(event.target.value);
                setPage(1);
                setLoading(true);
              }}
              className={inputClass}
            >
              <option value="all">Any expiry</option>
              <option value="never">Never expires</option>
              <option value="expiring">Has expiry</option>
            </select>
          </div>
        </div>

        {filtersActive && (
          <div className="mt-4 flex justify-end">
            <button
              type="button"
              onClick={clearFilters}
              className={`border-[3px] cursor-pointer border-black bg-white px-4 py-2 text-xs font-semibold uppercase tracking-[0.15em] hover:bg-black hover:text-white active:border-[5px] ${focusClass}`}
            >
              Clear search and filters
            </button>
          </div>
        )}
      </div>

      <div
        ref={listTop}
        className="mt-12 flex scroll-mt-24 flex-wrap items-end justify-between gap-3 border-b-[3px] border-black pb-3"
      >
        <h2 className="font-display text-2xl uppercase leading-none">
          Saved urls
        </h2>
        <div className="flex w-full flex-wrap gap-2 sm:w-auto sm:justify-end">
          {["csv", "json", "pdf"].map((format) => (
            <button
              key={format}
              type="button"
              onClick={() => handleExport(format)}
              disabled={exporting !== null}
              aria-label={`Export your urls as ${format.toUpperCase()}`}
              className={`${iconButtonClass} bg-white hover:bg-black hover:text-white disabled:cursor-not-allowed`}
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
      </div>

      {loading ? (
        <p
          role="status"
          className="mt-6 flex items-center justify-center gap-3 border-[3px] border-black bg-white px-4 py-3 font-mono text-sm"
        >
          <Spinner size={16} />
          Loading your urls...
        </p>
      ) : urls.length === 0 ? (
        <p className="mt-6 border-[3px] border-black bg-white p-6 font-mono text-sm">
          {filtersActive
            ? "No urls match your search or filters. Clear them above to see everything."
            : "Nothing here yet. Paste a url above and it will show up in this list."}
        </p>
      ) : (
        <ul className="mt-6 border-[3px] border-black bg-white">
          {urls.map((url) => (
            <li
              key={url.short_code}
              className="border-b-[3px] border-black p-5 last:border-b-0"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-display text-lg uppercase leading-none sm:text-xl">
                    {url.title || "Untitled url"}
                  </p>

                  <a
                    href={getShortUrl(url.short_code)}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-block font-mono text-sm font-bold text-[#0000FF] underline decoration-[3px] underline-offset-4"
                  >
                    {url.short_code}
                  </a>

                  <p
                    title={url.long_url}
                    className="mt-2 truncate font-mono text-xs"
                  >
                    {url.long_url}
                  </p>

                  <p className="mt-3 flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.15em] sm:text-[11px]">
                    <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                      Created {dateFormat.format(new Date(url.created_at))}
                    </span>
                    <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                      {url.expires_at
                        ? `Expires ${dateTimeFormat.format(new Date(url.expires_at))}`
                        : "Never expires"}
                    </span>
                    {url.is_custom_alias && (
                      <span className="whitespace-nowrap bg-black px-2 py-1 text-white">
                        Custom alias
                      </span>
                    )}
                  </p>
                </div>

                <div className="flex w-full shrink-0 flex-wrap justify-end gap-2 sm:w-auto">
                  <button
                    type="button"
                    onClick={() => handleShare(url)}
                    aria-label={`Share ${url.title || url.short_code}`}
                    className={`${iconButtonClass} bg-white hover:bg-black hover:text-white`}
                  >
                    <HugeiconsIcon
                      icon={Share01Icon}
                      size={16}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                  </button>

                  <button
                    type="button"
                    onClick={() =>
                      setQrCode(
                        qrCode === url.short_code ? null : url.short_code,
                      )
                    }
                    aria-expanded={qrCode === url.short_code}
                    aria-controls={`qr-${url.short_code}`}
                    aria-label={`${qrCode === url.short_code ? "Hide" : "Show"} QR code for ${url.title || url.short_code}`}
                    className={`${iconButtonClass} ${
                      qrCode === url.short_code
                        ? "bg-black text-white"
                        : "bg-white hover:bg-black hover:text-white"
                    }`}
                  >
                    <HugeiconsIcon
                      icon={QrCode01Icon}
                      size={16}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                  </button>

                  <button
                    type="button"
                    onClick={() => handleCopy(url.short_code)}
                    aria-label={`${copiedCode === url.short_code ? "Copied" : "Copy short url"} for ${url.title || url.short_code}`}
                    className={`${iconButtonClass} ${
                      copiedCode === url.short_code
                        ? "bg-black text-white"
                        : "bg-white hover:bg-black hover:text-white"
                    }`}
                  >
                    <HugeiconsIcon
                      icon={
                        copiedCode === url.short_code
                          ? CopyCheckIcon
                          : Copy01Icon
                      }
                      size={16}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                  </button>

                  {confirmCode === url.short_code ? (
                    <>
                      <button
                        type="button"
                        onClick={() => handleDelete(url.short_code)}
                        disabled={deletingCode === url.short_code}
                        aria-label={`Confirm delete ${url.title || url.short_code}`}
                        className={`${iconButtonClass} bg-black text-white hover:bg-white hover:text-black disabled:cursor-not-allowed`}
                      >
                        {deletingCode === url.short_code ? (
                          <Spinner size={16} />
                        ) : (
                          <HugeiconsIcon
                            icon={Tick02Icon}
                            size={16}
                            strokeWidth={2}
                            aria-hidden="true"
                          />
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmCode(null)}
                        disabled={deletingCode === url.short_code}
                        aria-label={`Cancel delete ${url.title || url.short_code}`}
                        className={`${iconButtonClass} bg-white hover:bg-black hover:text-white disabled:cursor-not-allowed`}
                      >
                        <HugeiconsIcon
                          icon={Cancel01Icon}
                          size={16}
                          strokeWidth={2}
                          aria-hidden="true"
                        />
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmCode(url.short_code)}
                      aria-label={`Delete ${url.title || url.short_code}`}
                      className={`${iconButtonClass} bg-white hover:bg-[#FF0000] hover:text-white`}
                    >
                      <HugeiconsIcon
                        icon={Delete01Icon}
                        size={16}
                        strokeWidth={2}
                        aria-hidden="true"
                      />
                    </button>
                  )}
                </div>
              </div>

              {qrCode === url.short_code && (
                <div
                  id={`qr-${url.short_code}`}
                  className="mt-4 flex flex-wrap items-center gap-4 border-[3px] border-black p-4"
                >
                  <QRCodeSVG
                    ref={qrSvgRef}
                    value={getShortUrl(url.short_code)}
                    size={144}
                    level="M"
                    marginSize={0}
                    bgColor="#FFFFFF"
                    fgColor="#000000"
                  />
                  <div className="min-w-0">
                    <p className="font-mono text-xs uppercase tracking-[0.15em]">
                      Scan to open
                    </p>
                    <p className="mt-1 break-all font-mono text-xs">
                      {getShortUrl(url.short_code)}
                    </p>
                    <button
                      type="button"
                      onClick={() => handleDownloadQr(url)}
                      aria-label={`Download QR code for ${url.title || url.short_code} as PNG`}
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
            </li>
          ))}
        </ul>
      )}

      {!loading && totalPages > 1 && (
        <nav
          aria-label="Pagination"
          className="mt-6 flex flex-wrap items-center gap-2"
        >
          {pageNumbers(page, totalPages).map((item) =>
            typeof item === "number" ? (
              <button
                key={item}
                type="button"
                onClick={() => goToPage(item)}
                aria-current={item === page ? "page" : undefined}
                className={`border-[3px] border-black px-3 py-2 font-mono text-sm ${focusClass} ${
                  item === page
                    ? "bg-black text-white"
                    : "bg-white hover:bg-black hover:text-white"
                }`}
              >
                {item}
              </button>
            ) : (
              <span
                key={item}
                aria-hidden="true"
                className="px-1 font-mono text-sm"
              >
                …
              </span>
            ),
          )}
        </nav>
      )}
    </section>
  );
};

export default Dashboard;
