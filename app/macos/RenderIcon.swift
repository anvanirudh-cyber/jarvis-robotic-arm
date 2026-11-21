import AppKit
import Foundation

let pixelSize = 1024
let output = CommandLine.arguments.dropFirst().first
    ?? "ios/JARVIS/Assets.xcassets/AppIcon.appiconset/AppIcon.png"
let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixelSize, pixelsHigh: pixelSize,
                              bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                              isPlanar: false, colorSpaceName: .deviceRGB,
                              bytesPerRow: 0, bitsPerPixel: 0)!
let graphics = NSGraphicsContext(bitmapImageRep: bitmap)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = graphics
let context = graphics.cgContext
context.setShouldAntialias(true)
context.setAllowsAntialiasing(true)
context.clear(CGRect(x: 0, y: 0, width: pixelSize, height: pixelSize))
context.translateBy(x: 0, y: CGFloat(pixelSize))
context.scaleBy(x: 2, y: -2)

// Re-render the existing monochrome JARVIS mark from its vector artwork;
// the shapes, spacing, and colors stay the same, with cleaner 1024px edges.
let plate = CGPath(roundedRect: CGRect(x: 0, y: 0, width: 512, height: 512),
                   cornerWidth: 116, cornerHeight: 116, transform: nil)
context.addPath(plate)
context.setFillColor(NSColor.black.cgColor)
context.fillPath()

func circle(_ radius: CGFloat, fill: NSColor?, stroke: NSColor, width: CGFloat) {
    let rect = CGRect(x: 256 - radius, y: 256 - radius, width: radius * 2, height: radius * 2)
    context.addEllipse(in: rect)
    if let fill {
        context.setFillColor(fill.cgColor)
        context.fillPath()
        context.addEllipse(in: rect)
    }
    context.setStrokeColor(stroke.cgColor)
    context.setLineWidth(width)
    context.strokePath()
}

circle(174, fill: nil, stroke: NSColor(white: 0.47, alpha: 1), width: 3)
circle(143, fill: NSColor(white: 0.035, alpha: 1), stroke: NSColor(white: 0.82, alpha: 1), width: 2)
circle(105, fill: NSColor(white: 0.067, alpha: 1), stroke: NSColor(white: 0.33, alpha: 1), width: 2)

let arcs = CGMutablePath()
arcs.move(to: CGPoint(x: 189, y: 203))
arcs.addCurve(to: CGPoint(x: 334, y: 171), control1: CGPoint(x: 212, y: 172), control2: CGPoint(x: 280, y: 156))
arcs.move(to: CGPoint(x: 323, y: 310))
arcs.addCurve(to: CGPoint(x: 183, y: 345), control1: CGPoint(x: 303, y: 339), control2: CGPoint(x: 240, y: 358))
context.addPath(arcs)
context.setStrokeColor(NSColor(white: 0.93, alpha: 1).cgColor)
context.setLineWidth(7)
context.setLineCap(.round)
context.strokePath()

circle(12, fill: NSColor(white: 0.85, alpha: 1), stroke: .clear, width: 0)

NSGraphicsContext.restoreGraphicsState()
guard let png = bitmap.representation(using: .png, properties: [:]) else {
    fatalError("Could not render the JARVIS app icon")
}
try png.write(to: URL(fileURLWithPath: output))
print("Sharpened the original JARVIS orb artwork at 1024 × 1024: \(output)")
