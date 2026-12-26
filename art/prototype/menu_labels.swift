// Draws the texts of the menus, white on black, one below the other (used by menu.py).
//     swift menu_labels.swift out.png width height size center|left label...
import AppKit

let a = CommandLine.arguments
let width = Int(a[2])!, height = Int(a[3])!, size = CGFloat(Double(a[4])!), left = a[5] == "left", labels = Array(a[6...])
let context = CGContext(data: nil, width: width, height: height * labels.count, bitsPerComponent: 8, bytesPerRow: 0,
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
context.setFillColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1))
context.fill(CGRect(x: 0, y: 0, width: width, height: height * labels.count))
let slant: CGFloat = 0.2
let font = CTFontCreateWithName("FZLTTHK--GBK1-0" as CFString, size, nil)    // Lantinghei SC Heavy
for (i, label) in labels.enumerated() {
    let text = NSAttributedString(string: label, attributes: [
        .font: font, .kern: size * 0.12, .foregroundColor: NSColor.white])
    let line = CTLineCreateWithAttributedString(text)
    let box = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
    let middle = CGFloat(height * (labels.count - 1 - i)) + CGFloat(height) / 2
    context.saveGState()
    context.translateBy(x: CGFloat(width) / 2, y: middle)
    context.concatenate(CGAffineTransform(a: 1, b: 0, c: slant, d: 1, tx: 0, ty: 0))
    context.textPosition = CGPoint(x: left ? -CGFloat(width) / 2 + size * 0.15 : -box.midX,
                                   y: left ? -size * 0.36 : -box.midY)
    CTLineDraw(line, context)
    context.restoreGState()
}
let image = NSBitmapImageRep(cgImage: context.makeImage()!)
try! image.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[1]))
