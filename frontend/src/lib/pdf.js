import { jsPDF } from "jspdf";
import { autoTable } from "jspdf-autotable";

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });

function formatDate(value) {
  return value ? dateFormat.format(new Date(value)) : "Never";
}

function baseDoc(title) {
  const doc = new jsPDF({ unit: "mm", format: "a4" });

  doc.setFillColor(0, 0, 0);
  doc.rect(0, 0, 210, 26, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("SHORTLI", 14, 12);
  doc.setFont("courier", "normal");
  doc.setFontSize(10);
  doc.text(title.toUpperCase(), 14, 21);
  doc.text(new Date().toISOString().slice(0, 10), 196, 21, {
    align: "right",
  });

  return doc;
}

function footer(doc) {
  return (data) => {
    doc.setFont("courier", "normal");
    doc.setFontSize(8);
    doc.setTextColor(130, 130, 130);
    doc.text("Shortli export", 14, 292);
    doc.text(`Page ${data.pageNumber}`, 196, 292, { align: "right" });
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

export function buildUserUrlsPdf(urls) {
  const doc = baseDoc("My URLs report");
  let y = 38;

  doc.setFont("courier", "normal");
  doc.setFontSize(10);
  doc.setTextColor(60, 60, 60);
  doc.text(`${urls.length} urls exported`, 14, y);
  y += 8;

  const { shown, note } = capped(urls);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc),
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

export function buildAdminPdf(stats, data) {
  const doc = baseDoc("Admin analytics report");
  let y = 38;

  y = sectionTitle(doc, "Summary", y);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc),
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
      ["Expired last 7 days", stats.expired_links_last_7_days],
    ],
  });
  y = doc.lastAutoTable.finalY + 12;

  y = sectionTitle(doc, "Top users", y);
  autoTable(doc, {
    ...tableTheme,
    didDrawPage: footer(doc),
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
  ];

  for (const table of tables) {
    y = sectionTitle(doc, table.title, y);
    const { shown, note } = capped(table.rows);
    autoTable(doc, {
      ...tableTheme,
      didDrawPage: footer(doc),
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
