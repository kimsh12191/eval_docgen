$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Read-Operation($op,$type){
 $t=$method.MakeGenericMethod($type).Invoke($null,@($op))
 $t.GetAwaiter().GetResult()
}
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('ko'))
if(!$engine){throw 'Korean Windows OCR language pack required'}
while(($line=[Console]::ReadLine()) -ne $null){
 try {
  $file=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($line))
  $stream=[Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
  $writer=[Windows.Storage.Streams.DataWriter]::new($stream)
  $writer.WriteBytes([IO.File]::ReadAllBytes($file))
  $null=Read-Operation $writer.StoreAsync() ([uint32])
  $writer.DetachStream() | Out-Null
  $stream.Seek(0)
  $dec=Read-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bmp=Read-Operation $dec.GetSoftwareBitmapAsync() ([Windows.Graphics.Imaging.SoftwareBitmap])
  $res=Read-Operation $engine.RecognizeAsync($bmp) ([Windows.Media.Ocr.OcrResult])
  $out=foreach($row in $res.Lines){
   foreach($w in $row.Words){
    $r=$w.BoundingRect
    ,@($w.Text,$r.X,$r.Y,$r.Width,$r.Height)
   }
  }
  [Console]::WriteLine((ConvertTo-Json -InputObject @($out) -Compress))
 } catch { [Console]::WriteLine((ConvertTo-Json -InputObject $_.Exception.Message -Compress)) }
 finally {if($bmp){$bmp.Dispose()};if($stream){$stream.Dispose()}}
}
