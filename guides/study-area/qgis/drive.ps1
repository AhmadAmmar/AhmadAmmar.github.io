# Drives ESA SNAP for the guide with real Windows input (SendInput), then captures the screen.
#   pwsh drive.ps1 -Do "click:237,120" -Wait 3 -Shot 01_open
# Actions (semicolon-separated), coordinates in physical screen pixels (1920 x 1080):
#   click:x,y  dbl:x,y  right:x,y  move:x,y  type:text  key:{ENTER} (SendKeys syntax)  sleep:ms
# The pointer glides to each target in small absolute moves first, because Java (Swing) ignores clicks
# that arrive without the pointer having entered the component.
param([string]$Do = "", [double]$Wait = 2, [string]$Shot = "", [string]$Proc = "snap64", [string]$OutDir = "")
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class SI {
  [StructLayout(LayoutKind.Sequential)] struct MI { public int dx, dy, data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct IN { public int type; public MI mi; public int pad1, pad2; }
  [DllImport("user32.dll")] static extern uint SendInput(uint n, IN[] i, int size);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern void keybd_event(byte k, byte s, int f, IntPtr e);
  [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(POINT p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, int f);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  // Minimise every top-level window of another process covering (x, y) until one owned by pid is there.
  public static string Under(int x, int y) {
    var p = new POINT(); p.X = x; p.Y = y; IntPtr h = WindowFromPoint(p); uint q; GetWindowThreadProcessId(h, out q);
    POINT c; GetCursorPos(out c); return "under=" + q + " cursor=" + c.X + "," + c.Y; }
  public static bool Clear(int x, int y, uint pid) {
    for (int k = 0; k < 8; k++) {
      var p = new POINT(); p.X = x; p.Y = y; IntPtr h = GetAncestor(WindowFromPoint(p), 2); uint q;
      GetWindowThreadProcessId(h, out q); if (q == pid) return true;
      ShowWindow(h, 6); System.Threading.Thread.Sleep(250); }
    return false; }
  [DllImport("user32.dll")] static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  public static uint FgPid() { uint q; GetWindowThreadProcessId(GetForegroundWindow(), out q); return q; }
  public static bool Front(IntPtr h) {          // Alt tap + attaching to the foreground thread lift Windows' foreground lock
    if (GetForegroundWindow() == h) return true;
    keybd_event(0x12, 0, 0, IntPtr.Zero); keybd_event(0x12, 0, 2, IntPtr.Zero);   // two taps: the second releases
    keybd_event(0x12, 0, 0, IntPtr.Zero); keybd_event(0x12, 0, 2, IntPtr.Zero);   // the menu bar the first activates
    uint dummy; uint fg = GetWindowThreadProcessId(GetForegroundWindow(), out dummy), me = GetCurrentThreadId();
    AttachThreadInput(me, fg, true);
    ShowWindow(h, 3); BringWindowToTop(h); SetForegroundWindow(h);
    AttachThreadInput(me, fg, false);
    System.Threading.Thread.Sleep(300); return GetForegroundWindow() == h; }
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] static extern void mouse_event(int f, int x, int y, int d, IntPtr e);
  // Move (flags with 0x8000): set the pointer, then a zero relative move so the window gets WM_MOUSEMOVE.
  // Buttons: mouse_event at the current position. (A hand-built INPUT struct had the wrong size on x64.)
  public static void M(int flags, int x, int y, int W, int H) {
    if ((flags & 0x8000) != 0) { SetCursorPos(x, y); mouse_event(0x0001, 0, 0, 0, IntPtr.Zero); }
    else mouse_event(flags, 0, 0, 0, IntPtr.Zero); }
}
"@
[SI]::SetProcessDPIAware() | Out-Null
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $W = $b.Width; $H = $b.Height
Get-Process claude -EA 0 | ? { $_.MainWindowTitle -eq 'Claude' } | % { [SI]::ShowWindow($_.MainWindowHandle, 6) | Out-Null }
$s = Get-Process $Proc | ? { $_.MainWindowHandle -ne 0 } | select -First 1
if (-not $s -or -not ([SI]::FgPid() -eq $s.Id -or [SI]::Front($s.MainWindowHandle) -or [SI]::Front($s.MainWindowHandle))) {
    if ($Do) { Write-Output "ABORTED: the target app is not in front, no input sent"; exit 2 } }
Start-Sleep -Milliseconds 300
function Glide([int]$x, [int]$y) {
    $p = New-Object SI+POINT; [SI]::GetCursorPos([ref]$p) | Out-Null
    for ($k = 1; $k -le 12; $k++) {
        $cx = $p.X + ($x - $p.X) * $k / 12; $cy = $p.Y + ($y - $p.Y) * $k / 12
        [SI]::M(0x8001, [int]$cx, [int]$cy, $W, $H); Start-Sleep -Milliseconds 15 }
    Start-Sleep -Milliseconds 150 }
function Btn($down, $up) { [SI]::M($down, 0, 0, $W, $H); Start-Sleep -Milliseconds 60; [SI]::M($up, 0, 0, $W, $H) }
foreach ($a in ($Do -split ';')) {
    if (-not $a) { continue }
    $k, $v = $a.Split(':', 2)
    if ($k -in 'click', 'dbl', 'right', 'move') {
        $x, $y = $v.Split(',') | % { [int]$_ }
        if (-not [SI]::Clear($x, $y, [uint32]$s.Id)) { Write-Output "ABORTED at $a : a non-SNAP window covers the point"; exit 3 }
        Glide $x $y
        if ($env:SNAP_DEBUG) { Write-Output "$a $([SI]::Under($x, $y)) snap=$($s.Id)" } }
    switch ($k) {
        "click" { Btn 2 4 }
        "dbl"   { Btn 2 4; Start-Sleep -Milliseconds 90; Btn 2 4 }
        "right" { Btn 8 16 }
        "type"  { [System.Windows.Forms.SendKeys]::SendWait(($v -replace '([+^%~(){}\[\]])', '{$1}')) }
        "key"   { [System.Windows.Forms.SendKeys]::SendWait($v) }
        "sleep" { Start-Sleep -Milliseconds ([int]$v) }
    }
    Start-Sleep -Milliseconds 600
}
Start-Sleep -Milliseconds ([int]($Wait * 1000))
if ($Shot) {
    $d = if ($OutDir) { $OutDir } else { Join-Path $PSScriptRoot "shots" }; New-Item -ItemType Directory -Force $d | Out-Null
    $bmp = New-Object System.Drawing.Bitmap $W, $H
    [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    $bmp.Save((Join-Path $d "$Shot.png")); "saved $Shot.png"
}
