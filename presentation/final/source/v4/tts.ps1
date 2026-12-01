# Synthesise each line of a UTF-8 file (one SSML document per line) with a Windows OneCore voice.
# Writes NNN.wav and NNN.json (word boundaries: start ms, end ms, start char position in the SSML).
param([string]$InFile, [string]$OutDir, [string]$Voice = "Julie")
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
$synth = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$synth.Voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ? { $_.DisplayName -like "*$Voice*" } | Select -First 1
$synth.Options.IncludeWordBoundaryMetadata = $true
Write-Host "voice:" $synth.Voice.DisplayName
$i = 0
foreach ($ln in (Get-Content -Encoding UTF8 $InFile)) {
  if ($ln.Trim() -eq "") { continue }
  $i++
  $stream = Await ($synth.SynthesizeSsmlToStreamAsync($ln)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
  $words = @()
  foreach ($track in $stream.TimedMetadataTracks) {
    foreach ($c in $track.Cues) {
      $words += [pscustomobject]@{ t = $c.StartTime.TotalMilliseconds; e = ($c.StartTime + $c.Duration).TotalMilliseconds; pos = $c.StartPositionInInput; text = $c.Text }
    }
  }
  $size = [uint32]$stream.Size
  $reader = New-Object Windows.Storage.Streams.DataReader($stream.GetInputStreamAt(0))
  $null = Await ($reader.LoadAsync($size)) ([uint32])
  $bytes = New-Object byte[] $size
  $reader.ReadBytes($bytes)
  [System.IO.File]::WriteAllBytes((Join-Path $OutDir ("{0:D3}.wav" -f $i)), $bytes)
  $json = ConvertTo-Json -InputObject @($words) -Depth 3
  [System.IO.File]::WriteAllText((Join-Path $OutDir ("{0:D3}.json" -f $i)), $json, (New-Object System.Text.UTF8Encoding $false))
}
Write-Host "done" $i
