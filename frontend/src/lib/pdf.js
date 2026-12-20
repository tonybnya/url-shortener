import { jsPDF } from "jspdf";
import { autoTable } from "jspdf-autotable";

import logoUrl from "../assets/logo.svg";

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

let logoPromise = null;

// Rasterize the SVG logo once (256px PNG) for embedding in the PDF.
function loadLogo() {
  logoPromise ??= new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = 256;
      canvas.height = 256;
      canvas.getContext("2d").drawImage(img, 0, 0, 256, 256);
      resolve(canvas.toDataURL("image/png"));
    };
    img.onerror = reject;
    img.src = logoUrl;
  });
  return logoPromise;
}

function formatDate(value) {
  return value ? dateFormat.format(new Date(value)) : "Never";
}

function baseDoc(title, logo) {
  const doc = new jsPDF({ unit: "mm", format: "a4" });

  doc.setFillColor(0, 0, 0);
  doc.rect(0, 0, 210, 26, "F");
  // Black logo on a white patch, matching the site footer treatment.
  doc.setFillColor(255, 255, 255);
  doc.rect(14, 6, 14, 14, "F");
  doc.addImage(logo, "PNG", 15.5, 7.5, 11, 11);
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("SHORTLI", 31, 12);
  doc.setFont("courier", "normal");
  doc.setFontSize(10);
  doc.text(title.toUpperCase(), 31, 21);
  doc.text(`${new Date().toISOString().slice(0, 19).replace("T", " ")}`, 196, 21, {
    align: "right",
  });

  return doc;
}

function footer(doc, logo) {
  return (data) => {
    // One shared vertical center for the logo and both texts.
    const centerY = 288.5;
    doc.addImage(logo, "PNG", 14, centerY - 2.5, 5, 5);
    doc.setFont("courier", "normal");
    doc.setFontSize(8);
    doc.setTextColor(130, 130, 130);
    doc.text("Shortli export", 20.5, centerY, { baseline: "middle" });
    doc.text(`Page ${data.pageNumber}`, 196, centerY, {
      align: "right",
      baseline: "middle",
    });
  };
}

const tableTheme = {
  styles: {
    font: "helvetica",
    fontSize: 8,
    cellPadding: 2,
    textColor: [20, 20, 20],
  },
  headStyles: { fillColor: [0, 0, 0], textColor: 255, fontStyle: "bold" },
  alternateRowStyles: { fillColor: [240, 240, 240] },
  didDrawPage: null,
};

function sectionTitle(doc, text, y) {
  doc.setTextColor(0, 0, 0);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(13);
  doc.text(text.toUpperCase(), 14, y);
  return y + 5;
}

function capped(rows, limit = 100) {
  return {
    shown: rows.slice(0, limit),
    note:
      rows.length > limit
        ? `Showing first ${limit} of ${rows.length} rows.`
        : null,
  };
}

export async function buildUserUrlsPdf(urls) {
  const logo = await loadLogo();
  const doc = baseDoc("My URLs report", logo);
  let y = 38;

  doc.setFont("courier", "normal");
  doc.setFontSize(10);
  doc.setTextColor(60, 60, 60);
  doc.text(`${urls.length} urls exported`, 14, y);
  y += 8;

  const { shown, note } = capped(urls);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc, logo),
    startY: y,
    head: [["Code", "Title", "Long URL", "Type", "Created", "Expires"]],
    body: shown.map((url) => [
      url.short_code,
      url.title || "Untitled url",
      url.long_url,
      url.is_custom_alias ? "Custom" : "Standard",
      formatDate(url.created_at),
      url.expires_at ? formatDate(url.expires_at) : "Never",
    ]),
    columnStyles: { 2: { cellWidth: 62 } },
  });
  y = doc.lastAutoTable.finalY + 6;
  if (note) {
    doc.setFont("courier", "normal");
    doc.setFontSize(9);
    doc.text(note, 14, y);
  }

  return doc;
}

export async function buildAdminPdf(stats, data) {
  const logo = await loadLogo();
  const doc = baseDoc("Admin analytics report", logo);
  let y = 38;

  y = sectionTitle(doc, "Summary", y);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc, logo),
    startY: y,
    head: [["Metric", "Value"]],
    body: [
      ["Total users", stats.total_users],
      ["Total urls", stats.total_links],
      ["Custom aliases", stats.custom_alias_links],
      ["Expiring urls", stats.expiring_links],
      ["Expired urls", stats.expired_links_total],
      ["Links last 7 days", stats.links_last_7_days],
      ["Users last 7 days", stats.users_last_7_days],
      ["Deleted urls", stats.deleted_links_total],
      ["Deleted last 7 days", stats.deleted_links_last_7_days],
      ["Deleted users", stats.deleted_users_total],
      ["Deleted users last 7 days", stats.deleted_users_last_7_days],
      ["Expired last 7 days", stats.expired_links_last_7_days],
    ],
  });
  y = doc.lastAutoTable.finalY + 12;

  y = sectionTitle(doc, "Top users", y);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc, logo),
    startY: y,
    head: [["Username", "Urls"]],
    body: stats.top_users.map((entry) => [entry.username, entry.link_count]),
  });
  y = doc.lastAutoTable.finalY + 12;

  const tables = [
    {
      title: "URLs",
      head: [["Code", "Title", "Owner", "Created", "Expires"]],
      rows: (data.urls || []).map((url) => [
        url.short_code,
        url.title || "Untitled url",
        url.username,
        formatDate(url.created_at),
        url.expires_at ? formatDate(url.expires_at) : "Never",
      ]),
    },
    {
      title: "Deleted URLs",
      head: [["Code", "Title", "Owner", "Deleted"]],
      rows: (data.deleted_urls || []).map((url) => [
        url.short_code,
        url.title || "Untitled url",
        url.username,
        formatDate(url.deleted_at),
      ]),
    },
    {
      title: "Expired URLs",
      head: [["Code", "Title", "Owner", "Expired", "Purged"]],
      rows: (data.expired_urls || []).map((url) => [
        url.short_code,
        url.title || "Untitled url",
        url.username,
        formatDate(url.expires_at),
        formatDate(url.purged_at),
      ]),
    },
    {
      title: "Deleted Users",
      head: [["Username", "Account created", "Deleted"]],
      rows: (data.deleted_users || []).map((deletedUser) => [
        deletedUser.username,
        formatDate(deletedUser.user_created_at),
        formatDate(deletedUser.deleted_at),
      ]),
    },
  ];

  for (const table of tables) {
    y = sectionTitle(doc, table.title, y);
    const { shown, note } = capped(table.rows);
    autoTable(doc, {
      ...tableTheme,
      didDrawPage: footer(doc, logo),
      startY: y,
      head: table.head,
      body: shown.length
        ? shown
        : [[...table.head.map(() => ""), "No rows"]].map((row) =>
            row.map((_, index) => (index === 0 ? "No rows" : "")),
          ),
    });
    y = doc.lastAutoTable.finalY + 4;
    if (note) {
      doc.setFont("courier", "normal");
      doc.setFontSize(9);
      doc.setTextColor(60, 60, 60);
      doc.text(note, 14, y);
      y += 6;
    }
    y += 8;
  }

  return doc;
}
