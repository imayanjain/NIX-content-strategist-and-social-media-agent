// Render every page of a PDF to PNG without poppler (macOS PDFKit).
// Build: swiftc scripts/pdf_to_png.swift -o <scratch>/pdf_to_png
// Run:   <scratch>/pdf_to_png "<file.pdf>" <output-folder>
import Foundation
import PDFKit
import AppKit

let args = CommandLine.arguments
guard args.count == 3 else { print("usage: pdf_to_png <file.pdf> <out-dir>"); exit(1) }
guard let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { print("cannot open pdf"); exit(1) }
let outDir = URL(fileURLWithPath: args[2])
try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
print("pages", doc.pageCount)
for i in 0..<doc.pageCount {
    guard let p = doc.page(at: i) else { continue }
    let b = p.bounds(for: .mediaBox)
    let w: CGFloat = 1400
    let s = w / b.width
    let img = NSImage(size: NSSize(width: w, height: b.height * s))
    img.lockFocus()
    NSColor.white.set()
    NSRect(x: 0, y: 0, width: w, height: b.height * s).fill()
    let ctx = NSGraphicsContext.current!.cgContext
    ctx.scaleBy(x: s, y: s)
    p.draw(with: .mediaBox, to: ctx)
    img.unlockFocus()
    if let t = img.tiffRepresentation, let r = NSBitmapImageRep(data: t),
       let png = r.representation(using: .png, properties: [:]) {
        try? png.write(to: outDir.appendingPathComponent("p\(i + 1).png"))
    }
}
