const tableBody = document.querySelector("#records");
const statusMessage = document.querySelector("#status");
const downloadButton = document.querySelector("#download");

const csvColumns = [
  ["bron_url", "bron_url"],
  ["meetmoment_utc", "meetmoment_utc"],
  ["model", "model"],
  ["uitvoering", "uitvoering"],
  ["bouwjaar", "bouwjaar"],
  ["kilometerstand", "kilometerstand"],
  ["brandstof", "brandstof"],
  ["vraagprijs_eur", "vraagprijs"],
  ["bijzonderheden", "bijzonderheden"],
];

let listings = [];

function renderListings(records) {
  tableBody.replaceChildren();

  for (const record of records) {
    const row = document.createElement("tr");
    const displayedValues = [
      record.model,
      record.uitvoering,
      record.bouwjaar,
      record.kilometerstand,
      record.brandstof,
      record.vraagprijs,
      record.bijzonderheden,
    ];

    for (const value of displayedValues) {
      const cell = document.createElement("td");
      cell.textContent = String(value);
      row.append(cell);
    }

    tableBody.append(row);
  }
}

function escapeCsvCell(value) {
  return `"${String(value).replaceAll('"', '""')}"`;
}

function downloadCsv() {
  const measuredAt = new Date().toISOString().replace(/\.\d{3}Z$/, "+00:00");
  const rows = [
    csvColumns.map(([column]) => column),
    ...listings.map((listing) =>
      csvColumns.map(([column, inputField]) =>
        column === "meetmoment_utc" ? measuredAt : listing[inputField],
      ),
    ),
  ];
  const csv = rows.map((row) => row.map(escapeCsvCell).join(",")).join("\r\n");
  const file = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const downloadUrl = URL.createObjectURL(file);
  const link = document.createElement("a");

  link.href = downloadUrl;
  link.download = "sample_measurements.csv";
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
  statusMessage.textContent = "De fictieve testrecords zijn als CSV gedownload.";
}

async function loadListings() {
  const sampleUrl = new URL("../data/sample_v60.json", import.meta.url);
  const response = await fetch(sampleUrl);
  if (!response.ok) {
    throw new Error(`Laden van testgegevens mislukt (HTTP ${response.status}).`);
  }

  const records = await response.json();
  if (!Array.isArray(records) || records.length === 0) {
    throw new Error("Het testbestand bevat geen records.");
  }

  listings = records;
  renderListings(listings);
  downloadButton.disabled = false;
  statusMessage.textContent = `${listings.length} fictieve testrecords geladen.`;
}

downloadButton.addEventListener("click", downloadCsv);

loadListings().catch((error) => {
  statusMessage.textContent = `Fout: ${error.message}`;
  statusMessage.classList.add("error");
});
