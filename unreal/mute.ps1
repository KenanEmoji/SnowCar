# usage: mute.ps1 <process id>. Mutes that one process in the Windows mixer. The program itself still plays and can record.
param([int]$Id, [int]$Wait = 90)
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class Enumerator {}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IEnumerator_ { int a(); int GetDefaultAudioEndpoint(int flow, int role, out IDevice d); }
[Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IDevice { int Activate(ref Guid id, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
[Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IManager { int a(); int b(); int GetSessionEnumerator(out ISessions s); }
[Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISessions { int GetCount(out int n); int GetSession(int i, [MarshalAs(UnmanagedType.IUnknown)] out object s); }
[Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IControl2 { int a(); int b(); int c(); int d(); int e(); int f(); int g(); int h(); int i(); int j(); int k(); int GetProcessId(out uint id); }
[Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IVolume { int SetMasterVolume(float v, ref Guid c); int GetMasterVolume(out float v); int SetMute([MarshalAs(UnmanagedType.Bool)] bool m, ref Guid c); int GetMute([MarshalAs(UnmanagedType.Bool)] out bool m); }
public static class Mixer {
  public static int Mute(uint pid) {
    IDevice d; ((IEnumerator_)new Enumerator()).GetDefaultAudioEndpoint(0, 1, out d); Guid g = new Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), none = Guid.Empty; object o; d.Activate(ref g, 23, IntPtr.Zero, out o);
    ISessions s; ((IManager)o).GetSessionEnumerator(out s); int n, hit = 0; s.GetCount(out n);
    for (int i = 0; i < n; i++) { object c; s.GetSession(i, out c); uint id; ((IControl2)c).GetProcessId(out id); if (id != pid) continue; ((IVolume)c).SetMute(true, ref none); bool m; ((IVolume)c).GetMute(out m); if (m) hit++; }
    return hit;
  }
}
'@
for ($i = 0; $i -lt $Wait * 4; $i++) { if (-not (Get-Process -Id $Id -ErrorAction SilentlyContinue)) { 'process ended'; exit 1 }; if ([Mixer]::Mute($Id) -gt 0) { "muted after $([math]::Round($i / 4)) s"; exit 0 }; Start-Sleep -Milliseconds 250 }
'no sound session found'; exit 1
