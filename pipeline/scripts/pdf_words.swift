// Words of a PDF with their positions, for tables whose text order is scrambled (macOS; PDFKit).
// Usage: swift scripts/pdf_words.swift <pdf> <out.tsv> [<first page> <last page>]
// Writes one line per word: page, left, right, middle height from the top (points), text.
import PDFKit

let args = CommandLine.arguments
guard args.count >= 3, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
  FileHandle.standardError.write("usage: pdf_words.swift <pdf> <out.tsv> [first last]\n".data(using: .utf8)!)
  exit(2)
}
let first = args.count > 4 ? Int(args[3])! : 1
let last = args.count > 4 ? min(Int(args[4])!, doc.pageCount) : doc.pageCount
var out = ""
for n in first...last {
  guard let page = doc.page(at: n - 1), let text = page.string as NSString? else { continue }
  let box = page.bounds(for: .mediaBox)
  let turned = page.rotation
  // Bounds come from a selection of each word: single character indexes drift from the text.
  let whole = NSRange(location: 0, length: text.length)
  for m in try NSRegularExpression(pattern: "\\S+").matches(in: text as String, range: whole) {
    guard let bounds = page.selection(for: m.range)?.bounds(for: page), !bounds.isEmpty else { continue }
    var (l, r, y) = (bounds.minX - box.minX, bounds.maxX - box.minX, box.maxY - bounds.midY)
    if turned == 90 { (l, r, y) = (bounds.minY - box.minY, bounds.maxY - box.minY, bounds.midX - box.minX) }
    if turned == 270 { (l, r, y) = (box.maxY - bounds.maxY, box.maxY - bounds.minY, box.maxX - bounds.midX) }
    out += String(format: "%d\t%.1f\t%.1f\t%.1f\t", n, l, r, y) + text.substring(with: m.range) + "\n"
  }
}
try out.write(toFile: args[2], atomically: true, encoding: .utf8)
