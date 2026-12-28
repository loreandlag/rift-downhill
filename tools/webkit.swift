// The game in the engine of Safari, without Safari: swiftc -O tools/webkit.swift -o build/webkit && build/webkit URL WxH script.js [scale]
// The script is the body of an async function; `await shot(name)` writes shots/name.png, `log(...)` prints, `await memory()` gives megabytes of the page and of its graphics process.
import WebKit
final class Host: NSObject, WKScriptMessageHandlerWithReply, WKNavigationDelegate {
  let web: WKWebView, win: NSWindow; var js = ""
  init(_ w: Int, _ h: Int) {
    let c = WKWebViewConfiguration(); c.websiteDataStore = .nonPersistent(); c.preferences.setValue(true, forKey: "developerExtrasEnabled"); c.mediaTypesRequiringUserActionForPlayback = .all
    web = WKWebView(frame: NSRect(x: 0, y: 0, width: w, height: h), configuration: c); win = NSWindow(contentRect: NSRect(x: -3000, y: -3000, width: w, height: h), styleMask: .borderless, backing: .buffered, defer: false); super.init()
    c.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "host")
    c.userContentController.addUserScript(WKUserScript(source: "window.HOST=(k,v)=>webkit.messageHandlers.host.postMessage([k,String(v)]);for(const k of ['log','error','warn']){const o=console[k];console[k]=(...a)=>{HOST('log',k+': '+a.map(x=>x?.stack??x).join(' ').slice(0,600));o(...a)}};addEventListener('error',e=>HOST('log','uncaught: '+e.message));addEventListener('unhandledrejection',e=>HOST('log','rejected: '+(e.reason?.message??e.reason)));", injectionTime: .atDocumentStart, forMainFrameOnly: true))
    web.navigationDelegate = self; let off = Selector(("_setWindowOcclusionDetectionEnabled:")); if web.responds(to: off) { typealias F = @convention(c) (AnyObject, Selector, Bool) -> Void; unsafeBitCast(web.method(for: off), to: F.self)(web, off, false) }
    win.contentView = web; win.orderBack(nil)
  }
  func webView(_ w: WKWebView, didCommit n: WKNavigation!) { if !js.isEmpty { let j = js; js = ""; DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.run(j) } } }
  func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { print("not loaded:", e.localizedDescription); exit(1) }
  func webViewWebContentProcessDidTerminate(_ w: WKWebView) { print("the page was killed"); exit(3) }
  func pid(_ k: String) -> Int { (web.value(forKey: k) as? NSNumber)?.intValue ?? 0 }
  func mega(_ p: Int) -> String { if p == 0 { return "?" }; let t = Process(), o = Pipe(); t.executableURL = URL(fileURLWithPath: "/usr/bin/footprint"); t.arguments = ["-p", "\(p)"]; t.standardOutput = o; t.standardError = Pipe(); try? t.run(); let d = o.fileHandleForReading.readDataToEndOfFile(); t.waitUntilExit(); let s = String(data: d, encoding: .utf8) ?? ""; return s.components(separatedBy: "\n").first { $0.contains("Footprint:") }.map { String($0[$0.range(of: "Footprint:")!.upperBound...]).components(separatedBy: "(")[0].trimmingCharacters(in: .whitespaces) } ?? "?" }
  func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage, replyHandler r: @escaping (Any?, String?) -> Void) {
    let a = m.body as! [String]; switch a[0] {
    case "shot": web.takeSnapshot(with: nil) { i, e in if let t = i?.tiffRepresentation, let b = NSBitmapImageRep(data: t), let p = b.representation(using: .png, properties: [:]) { try? p.write(to: URL(fileURLWithPath: "shots/\(a[1]).png")) }; r(1, e?.localizedDescription) }
    case "memory": r("page \(mega(pid("_webProcessIdentifier"))), graphics \(mega(pid("_gpuProcessIdentifier")))", nil)
    default: print(a[1]); fflush(stdout); r(1, nil) }
  }
  func run(_ js: String) { web.callAsyncJavaScript("const log=(...a)=>HOST('log',a.map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' ')),shot=n=>HOST('shot',n),memory=()=>HOST('memory',''),wait=t=>new Promise(f=>setTimeout(f,t)),until=async(f,t=60000)=>{const a=Date.now();while(Date.now()-a<t){try{if(await f())return true}catch{}await wait(100)}log('timeout: '+f);return false};" + js, arguments: [:], in: nil, in: .page) { x in if case .failure(let e) = x { print("script:", (e as NSError).userInfo["WKJavaScriptExceptionMessage"] ?? e) }; exit(0) } }
}
let a = CommandLine.arguments, s = a[2].split(separator: "x").map { Int($0)! }; let app = NSApplication.shared; app.setActivationPolicy(.accessory); let h = Host(s[0], s[1]); let js = try! String(contentsOfFile: a[3], encoding: .utf8)
h.js = js; h.web.load(URLRequest(url: URL(string: a[1])!)); DispatchQueue.main.asyncAfter(deadline: .now() + 170) { print("took too long"); exit(1) }; app.run()
