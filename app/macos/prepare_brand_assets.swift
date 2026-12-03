import AppKit
import Foundation

guard CommandLine.arguments.count == 4 else {
    fatalError("Usage: prepare_brand_assets.swift MARK.png CIRCULAR_SCREENSHOT.png PROJECT_ROOT")
}

let markURL = URL(fileURLWithPath: CommandLine.arguments[1])
let circularURL = URL(fileURLWithPath: CommandLine.arguments[2])
let projectRoot = URL(fileURLWithPath: CommandLine.arguments[3], isDirectory: true)
let iconURL = projectRoot.appendingPathComponent("ios/JARVIS/Assets.xcassets/AppIcon.appiconset/AppIcon.png")
let circularSet = projectRoot.appendingPathComponent("ios/JARVIS/Assets.xcassets/JarvisCircular.imageset")
let macAssets = projectRoot.appendingPathComponent("macos/Assets")
try FileManager.default.createDirectory(at: circularSet, withIntermediateDirectories: true)
try FileManager.default.createDirectory(at: macAssets, withIntermediateDirectories: true)

func image(at url: URL) -> CGImage {
    guard let source = NSImage(contentsOf: url),
          let cgImage = source.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        fatalError("Could not read image at \(url.path)")
    }
    return cgImage
}

func writePNG(_ bitmap: NSBitmapImageRep, to url: URL) throws {
    guard let data = bitmap.representation(using: .png, properties: [:]) else {
        fatalError("Could not encode PNG at \(url.path)")
    }
    try data.write(to: url)
}

func bitmap(width: Int, height: Int) -> NSBitmapImageRep {
    NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: height,
                     bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                     isPlanar: false, colorSpaceName: .deviceRGB,
                     bytesPerRow: 0, bitsPerPixel: 0)!
}

let mark = image(at: markURL)
let icon = bitmap(width: 1024, height: 1024)
NSGraphicsContext.saveGraphicsState()
let iconContext = NSGraphicsContext(bitmapImageRep: icon)!
NSGraphicsContext.current = iconContext
iconContext.imageInterpolation = .high
iconContext.cgContext.translateBy(x: 512, y: 512)
iconContext.cgContext.scaleBy(x: 1.23, y: 1.23)
iconContext.cgContext.translateBy(x: -512, y: -512)
iconContext.cgContext.draw(mark, in: CGRect(x: 0, y: 0, width: 1024, height: 1024))
NSGraphicsContext.restoreGraphicsState()
try writePNG(icon, to: iconURL)

let enlargedMark = bitmap(width: mark.width, height: mark.height)
NSGraphicsContext.saveGraphicsState()
let markContext = NSGraphicsContext(bitmapImageRep: enlargedMark)!
NSGraphicsContext.current = markContext
markContext.imageInterpolation = .high
markContext.cgContext.translateBy(x: CGFloat(mark.width) / 2, y: CGFloat(mark.height) / 2)
markContext.cgContext.scaleBy(x: 1.9, y: 1.9)
markContext.cgContext.translateBy(x: -CGFloat(mark.width) / 2, y: -CGFloat(mark.height) / 2)
markContext.cgContext.draw(mark, in: CGRect(x: 0, y: 0, width: mark.width, height: mark.height))
NSGraphicsContext.restoreGraphicsState()
let markBitmap = NSBitmapImageRep(cgImage: enlargedMark.cgImage!)
let samples = [(0, 0), (mark.width - 1, 0), (0, mark.height - 1),
               (mark.width - 1, mark.height - 1)]
let cornerLuminance = samples.reduce(0.0) { total, point in
    let color = (markBitmap.colorAt(x: point.0, y: point.1) ?? .black)
        .usingColorSpace(.deviceRGB)!
    return total + 0.2126 * color.redComponent + 0.7152 * color.greenComponent + 0.0722 * color.blueComponent
} / Double(samples.count)
let bytesPerRow = mark.width * 4
let pixels = UnsafeMutablePointer<UInt8>.allocate(capacity: bytesPerRow * mark.height)
pixels.initialize(repeating: 0, count: bytesPerRow * mark.height)
for y in 0..<mark.height {
    for x in 0..<mark.width {
        let color = (markBitmap.colorAt(x: x, y: y) ?? .black).usingColorSpace(.deviceRGB)!
        let luminance = 0.2126 * color.redComponent + 0.7152 * color.greenComponent + 0.0722 * color.blueComponent
        let alpha = max(0, min(1, (luminance - cornerLuminance - 0.08) / (0.55 - cornerLuminance)))
        let value = UInt8((alpha * 255).rounded())
        let pixel = pixels.advanced(by: y * bytesPerRow + x * 4)
        pixel[0] = value
        pixel[1] = value
        pixel[2] = value
        pixel[3] = value
    }
}
let menuIconURL = macAssets.appendingPathComponent("MenuBarIcon.png")
let templateContext = CGContext(data: pixels, width: mark.width, height: mark.height,
                                bitsPerComponent: 8, bytesPerRow: bytesPerRow,
                                space: CGColorSpaceCreateDeviceRGB(),
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue |
                                    CGBitmapInfo.byteOrder32Big.rawValue)!
try writePNG(NSBitmapImageRep(cgImage: templateContext.makeImage()!), to: menuIconURL)
pixels.deallocate()

let circular = image(at: circularURL)
guard let crop = circular.cropping(to: CGRect(x: 390, y: 180, width: 290, height: 235)) else {
    fatalError("Could not crop the circular J.A.R.V.I.S artwork")
}
let cropBitmap = NSBitmapImageRep(cgImage: crop)
let cleanBytesPerRow = crop.width * 4
let cleanPixels = UnsafeMutablePointer<UInt8>.allocate(capacity: cleanBytesPerRow * crop.height)
cleanPixels.initialize(repeating: 0, count: cleanBytesPerRow * crop.height)
for y in 0..<crop.height {
    for x in 0..<crop.width {
        let color = (cropBitmap.colorAt(x: x, y: y) ?? .black).usingColorSpace(.deviceRGB)!
        let luminance = 0.2126 * color.redComponent + 0.7152 * color.greenComponent + 0.0722 * color.blueComponent
        let pixel = cleanPixels.advanced(by: y * cleanBytesPerRow + x * 4)
        pixel[0] = UInt8((luminance < 0.025 ? 0 : color.redComponent * 255).rounded())
        pixel[1] = UInt8((luminance < 0.025 ? 0 : color.greenComponent * 255).rounded())
        pixel[2] = UInt8((luminance < 0.025 ? 0 : color.blueComponent * 255).rounded())
        pixel[3] = 255
    }
}
let cleanContext = CGContext(data: cleanPixels, width: crop.width, height: crop.height,
                            bitsPerComponent: 8, bytesPerRow: cleanBytesPerRow,
                            space: CGColorSpaceCreateDeviceRGB(),
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue |
                                CGBitmapInfo.byteOrder32Big.rawValue)!
let circularBitmap = NSBitmapImageRep(cgImage: cleanContext.makeImage()!)
let circularAssetURL = circularSet.appendingPathComponent("JarvisCircular.png")
try writePNG(circularBitmap, to: circularAssetURL)
try writePNG(circularBitmap, to: macAssets.appendingPathComponent("JarvisCircular.png"))
try Data("""
{
  "images" : [
    { "filename" : "JarvisCircular.png", "idiom" : "universal" }
  ],
  "info" : { "author" : "xcode", "version" : 1 }
}
""".utf8).write(to: circularSet.appendingPathComponent("Contents.json"))
cleanPixels.deallocate()
print("Prepared 1024px app icon, monochrome menu bar template, and circular wordmark artwork.")
