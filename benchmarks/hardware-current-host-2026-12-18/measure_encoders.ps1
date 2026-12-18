param([Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
$ff = Join-Path $Root 'work\ffmpeg\ffmpeg-9.1-essentials_build\bin\ffmpeg.exe'
$input = Join-Path $Root 'work\ucs-creative-wave-media\engine.webm'
$outdir = Join-Path $Root 'work\hardware-benchmark\encoding'
New-Item -ItemType Directory -Force $outdir | Out-Null
$results = [System.Collections.Generic.List[object]]::new()
$logical = [Environment]::ProcessorCount
foreach ($spec in @(
  @{name='cpu_1080p_run1'; encoder='libx264'; size='1920:1080'; extra=@('-preset','veryfast','-crf','23')},
  @{name='qsv_1080p_run1'; encoder='h264_qsv'; size='1920:1080'; extra=@('-preset','veryfast','-global_quality','25')},
  @{name='cpu_1080p_run2'; encoder='libx264'; size='1920:1080'; extra=@('-preset','veryfast','-crf','23')},
  @{name='qsv_1080p_run2'; encoder='h264_qsv'; size='1920:1080'; extra=@('-preset','veryfast','-global_quality','25')},
  @{name='qsv_4k_run1'; encoder='h264_qsv'; size='3840:2160'; extra=@('-preset','veryfast','-global_quality','25')}
)) {
  $dst=Join-Path $outdir ($spec.name+'.mp4')
  $args=[System.Collections.Generic.List[string]]::new()
  foreach($a in @('-hide_banner','-nostdin','-y','-i',$input,'-an','-vf',"scale=$($spec.size):flags=fast_bilinear",'-c:v',$spec.encoder)){$args.Add([string]$a)}
  foreach($a in $spec.extra){$args.Add([string]$a)}
  $args.Add($dst)
  $psi=[System.Diagnostics.ProcessStartInfo]::new()
  $psi.FileName=$ff; $psi.UseShellExecute=$false; $psi.CreateNoWindow=$true
  $psi.RedirectStandardError=$true; $psi.RedirectStandardOutput=$true
  foreach($a in $args){$psi.ArgumentList.Add($a)}
  $proc=[System.Diagnostics.Process]::new(); $proc.StartInfo=$psi
  $watch=[System.Diagnostics.Stopwatch]::StartNew(); [void]$proc.Start()
  $peakWs=0L; $cpuAtStart=0.0; $gpuSamples=[System.Collections.Generic.List[double]]::new(); $vramSamples=[System.Collections.Generic.List[double]]::new()
  while(-not $proc.HasExited){
    try {
      $gp=Get-Process -Id $proc.Id -ErrorAction Stop
      if($gp.WorkingSet64 -gt $peakWs){$peakWs=$gp.WorkingSet64}
      $cpuAtStart=$gp.CPU
      $c=Get-Counter -Counter '\GPU Engine(*)\Utilization Percentage' -ErrorAction SilentlyContinue
      foreach($s in $c.CounterSamples){if($s.Path -match "pid_$($proc.Id)_" -and $s.Path -match 'engtype_VideoEncode'){$gpuSamples.Add([double]$s.CookedValue)}}
      $m=Get-Counter -Counter '\GPU Process Memory(*)\Shared Usage' -ErrorAction SilentlyContinue
      foreach($s in $m.CounterSamples){if($s.Path -match "pid_$($proc.Id)_"){$vramSamples.Add([double]$s.CookedValue)}}
    } catch {}
    Start-Sleep -Milliseconds 500
  }
  $proc.WaitForExit(); $watch.Stop(); $stderr=$proc.StandardError.ReadToEnd(); $stdout=$proc.StandardOutput.ReadToEnd()
  $results.Add([pscustomobject]@{case=$spec.name;encoder=$spec.encoder;resolution=$spec.size;exit_code=$proc.ExitCode;wall_seconds=[math]::Round($watch.Elapsed.TotalSeconds,3);process_cpu_seconds=[math]::Round($cpuAtStart,3);average_process_cpu_percent=if($watch.Elapsed.TotalSeconds -gt 0){[math]::Round(($cpuAtStart/$watch.Elapsed.TotalSeconds/$logical)*100,1)}else{0};peak_working_set_MB=[math]::Round($peakWs/1MB,1);max_gpu_video_encode_percent=if($gpuSamples.Count){[math]::Round(($gpuSamples|Measure-Object -Maximum).Maximum,1)}else{$null};peak_process_shared_gpu_memory_MB=if($vramSamples.Count){[math]::Round(($vramSamples|Measure-Object -Maximum).Maximum/1MB,1)}else{$null};output_MB=if(Test-Path $dst){[math]::Round((Get-Item $dst).Length/1MB,2)}else{$null};error_tail=if($proc.ExitCode -ne 0){$stderr.Substring([math]::Max(0,$stderr.Length-2400))}else{$null}})
  if($proc.ExitCode -ne 0 -and $spec.encoder -eq 'h264_qsv') { break }
}
$results | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $Root 'work\hardware-benchmark\hardware-metrics.json') -Encoding utf8
$results | Format-Table -AutoSize
