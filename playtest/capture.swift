// Explicit --images only. Window capture excludes the desktop, cursor,
// other windows, microphone and system audio, even when the game is covered.
import Foundation
import AppKit
import ScreenCaptureKit

@main struct Capture {
    enum Failed: Error { case unavailable, permission, window, image }
    @MainActor static func main() async {
        // A command-line process has no WindowServer connection until AppKit starts.
        NSApplication.shared.setActivationPolicy(.prohibited)
        do { try await capture() }
        catch {
            FileHandle.standardError.write(Data("Game capture unavailable: \(error)\n".utf8))
            exit(1)
        }
    }
    @MainActor static func capture() async throws {
        let args=CommandLine.arguments
        guard args.count==3, let pid=Int32(args[1]), pid>0 else { throw Failed.unavailable }
        guard CGPreflightScreenCaptureAccess() else { throw Failed.permission }
        let out=URL(fileURLWithPath:args[2],isDirectory:true)
        let content=try await SCShareableContent.excludingDesktopWindows(true,onScreenWindowsOnly:false)
        guard let w=content.windows.filter({
            $0.owningApplication?.processID==pid && $0.windowLayer==0 &&
            $0.frame.width>400 && $0.frame.height>240 &&
            ($0.title?.contains("Dirt Town")==true || $0.owningApplication?.applicationName=="Dirt Town")
        }).max(by: { $0.frame.width<$1.frame.width }) else { throw Failed.window }
        let filter=SCContentFilter(desktopIndependentWindow:w)
        let cfg=SCStreamConfiguration()
        cfg.width=min(Int(w.frame.width),1440)
        cfg.height=Int(Double(cfg.width)*w.frame.height/w.frame.width)
        cfg.showsCursor=false
        cfg.capturesAudio=false
        cfg.ignoreShadowsSingleWindow=true
        cfg.includeChildWindows=false
        var bytes=0
        while bytes<512*1024*1024 {
            let image=try await SCScreenshotManager.captureImage(contentFilter:filter,configuration:cfg)
            let ms=Int64(Date().timeIntervalSince1970*1000)
            try autoreleasepool {
                guard let data=NSBitmapImageRep(cgImage:image).representation(using:.jpeg,properties:[.compressionFactor:0.78])
                    else { throw Failed.image }
                try data.write(to:out.appendingPathComponent("\(ms).jpg"),options:.atomic)
                try Data("\(ms).jpg".utf8).write(to:out.appendingPathComponent("latest.txt"),options:.atomic)
                bytes+=data.count
            }
            try await Task.sleep(nanoseconds:200_000_000)
        }
    }
}
