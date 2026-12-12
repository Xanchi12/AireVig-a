# Configura las credenciales temporales de AWS Academy Learner Lab.
# Ejecutar en PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\deploy\configurar_aws_academy.ps1
# Las claves se guardan solo en tu perfil local de AWS CLI.

$ErrorActionPreference = "Stop"

$aws = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
if (-not (Test-Path $aws)) {
    $comando = Get-Command aws -ErrorAction SilentlyContinue
    if ($comando) { $aws = $comando.Source }
}
if (-not $aws) {
    Write-Host "No se encontro AWS CLI. Instalalo con: winget install --id Amazon.AWSCLI -e" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "  Configuracion de AWS Academy Learner Lab" -ForegroundColor Cyan
Write-Host "  Pega las credenciales de AWS Details > AWS CLI > Show" -ForegroundColor DarkGray
Write-Host ""

$access = Read-Host "Access Key ID"
$secretSeguro = Read-Host "Secret Access Key" -AsSecureString
$tokenSeguro = Read-Host "Session Token" -AsSecureString
$region = Read-Host "Region [us-east-1]"
if ([string]::IsNullOrWhiteSpace($region)) { $region = "us-east-1" }

function Convertir-Seguro([Security.SecureString]$valor) {
    $puntero = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($valor)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($puntero) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($puntero) }
}

$secret = Convertir-Seguro $secretSeguro
$token = Convertir-Seguro $tokenSeguro

& $aws configure set aws_access_key_id $access --profile awsacademy
& $aws configure set aws_secret_access_key $secret --profile awsacademy
& $aws configure set aws_session_token $token --profile awsacademy
& $aws configure set region $region --profile awsacademy
& $aws configure set output json --profile awsacademy

Write-Host ""
Write-Host "Verificando identidad con AWS..." -ForegroundColor Cyan
& $aws sts get-caller-identity --profile awsacademy

Write-Host ""
Write-Host "Listo. Perfil: awsacademy | Region: $region" -ForegroundColor Green
Write-Host "No compartas estas credenciales. Expiran al terminar el laboratorio." -ForegroundColor Yellow
