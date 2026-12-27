// Draws single characters, white on black, one cell below the other on a common base line (used by glyphs.py).
//     glyphs out.png width height size character...
import AppKit

let a = CommandLine.arguments
let width = Int(a[2])!, height = Int(a[3])!, size = CGFloat(Double(a[4])!), glyphs = Array(a[5...])
let context = CGContext(data: nil, width: width, height: height * glyphs.count, bitsPerComponent: 8, bytesPerRow: 0,
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
context.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1))
context.fill(CGRect(x: 0, y: 0, width: width, height: height * glyphs.count))
let font = NSFont(name: "PingFangSC-Semibold", size: size)!
for (i, glyph) in glyphs.enumerated() {
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: glyph, attributes: [
        .font: font, .foregroundColor: NSColor.white]))
    let advance = CGFloat(CTLineGetTypographicBounds(line, nil, nil, nil))
    let cell = CGFloat(glyph.utf8.count > 1 ? size : size / 2), scale = min(1, cell / advance)
    context.saveGState()
    context.translateBy(x: 8 + (cell - advance * scale) / 2, y: CGFloat(height * (glyphs.count - 1 - i)) + 8 + size * 0.14)
    context.scaleBy(x: scale, y: 1)
    context.textPosition = .zero
    CTLineDraw(line, context)
    context.restoreGState()
}
try! NSBitmapImageRep(cgImage: context.makeImage()!).representation(using: .png, properties: [:])!
    .write(to: URL(fileURLWithPath: a[1]))
