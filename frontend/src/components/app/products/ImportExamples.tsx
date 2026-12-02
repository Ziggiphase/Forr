import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { buttonClass } from "@/components/app/ui";

// What an upload should look like, shown before the owner picks a file (CSV and Excel only).
// The same rows are in the downloadable templates under public/templates/.

const HEADERS = ["Product name", "Stock", "Description", "Price"] as const;
const ROWS = [
  ["Ankara tote bag", "12", "Hand-sewn, 40 x 35 cm", "8500"],
  ["Leather sandals", "5", "Sizes 38 to 44", "15000"],
  ["Shea butter (250 g)", "30", "Unrefined, from Kwara", "3500"],
];
const TEMPLATE = "/templates/forr-products-template";

// How a CSV line is written: fields with a comma are wrapped in quotes.
const csvLine = (cells: readonly string[]) => cells.map((c) => (c.includes(",") ? `"${c}"` : c)).join(",");

export default function ImportExamples() {
  return (
    <section aria-labelledby="import-examples" className="space-y-4">
      <div>
        <h3 id="import-examples" className="text-sm font-semibold text-ink">
          How your file should look
        </h3>
        <p className="mt-1 text-sm text-slate">
          One product per row, with these four columns in the first row: <strong className="text-ink">Product name</strong>,{" "}
          <strong className="text-ink">Stock</strong> (how many you have), <strong className="text-ink">Description</strong> and{" "}
          <strong className="text-ink">Price</strong> in naira, numbers only (8500, not ₦8,500). You can add a Category column too.
        </p>
      </div>

      {/* Stacked, not side by side: the upload opens in a dialog, and the Price column must stay visible. */}
      <div className="grid gap-4">
        <figure className="overflow-hidden rounded-xl border border-line bg-white">
          <figcaption className="flex items-center gap-2 border-b border-line bg-mist px-3 py-2 text-xs font-medium text-ink">
            <FileSpreadsheet className="h-4 w-4 text-coral" aria-hidden /> Excel (.xlsx)
          </figcaption>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[30rem] border-collapse text-left text-xs">
              <thead>
                <tr className="bg-mist/60 text-slate">
                  <th className="w-8 border border-line px-1 py-1 text-center font-normal" aria-hidden />
                  {["A", "B", "C", "D"].map((letter) => (
                    <th key={letter} className="border border-line px-2 py-1 text-center font-normal">
                      {letter}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="border border-line bg-mist/60 px-1 py-1 text-center text-slate">1</td>
                  {HEADERS.map((h) => (
                    <td key={h} className="border border-line px-2 py-1 font-semibold text-ink">
                      {h}
                    </td>
                  ))}
                </tr>
                {ROWS.map((row, i) => (
                  <tr key={row[0]}>
                    <td className="border border-line bg-mist/60 px-1 py-1 text-center text-slate">{i + 2}</td>
                    {row.map((cell, j) => (
                      <td key={j} className={`border border-line px-2 py-1 text-ink ${j === 1 || j === 3 ? "text-right" : ""}`}>
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="border-t border-line px-3 py-2 text-xs text-slate">Only the first sheet is read.</p>
        </figure>

        <figure className="overflow-hidden rounded-xl border border-line bg-white">
          <figcaption className="flex items-center gap-2 border-b border-line bg-mist px-3 py-2 text-xs font-medium text-ink">
            <FileText className="h-4 w-4 text-coral" aria-hidden /> CSV (.csv), opened in a text editor
          </figcaption>
          <pre className="overflow-x-auto px-3 py-2 font-mono text-xs leading-6 text-ink">
            {[csvLine(HEADERS), ...ROWS.map(csvLine)].join("\n")}
          </pre>
          <p className="border-t border-line px-3 py-2 text-xs text-slate">
            From Excel or Google Sheets: File, then Save as (or Download), then CSV.
          </p>
        </figure>
      </div>

      <div className="flex flex-wrap gap-3">
        <a href={`${TEMPLATE}.xlsx`} download className={buttonClass.secondary}>
          <Download className="h-4 w-4" aria-hidden /> Excel template
        </a>
        <a href={`${TEMPLATE}.csv`} download className={buttonClass.secondary}>
          <Download className="h-4 w-4" aria-hidden /> CSV template
        </a>
      </div>
    </section>
  );
}
