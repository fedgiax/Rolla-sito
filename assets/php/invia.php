<?php
// Riceve il modulo contatti e lo inoltra per e-mail a info@rolla.it, con l'eventuale disegno allegato.
// Richiede PHP con la funzione mail() attiva sull'hosting (standard nella maggior parte degli hosting condivisi).
// DA VERIFICARE con l'hosting: mittente autorizzato (FROM) e limite di dimensione degli upload.

const TO   = 'info@rolla.it';
const FROM = 'sito@rolla.it';           // deve essere una casella del dominio rolla.it
const MAX_BYTES = 10 * 1024 * 1024;     // 10 MB
const ALLOWED = ['pdf','dxf','dwg','step','stp','zip'];

header('Content-Type: application/json; charset=utf-8');

function fail($code, $msg) { http_response_code($code); echo json_encode(['ok' => false, 'error' => $msg]); exit; }

if ($_SERVER['REQUEST_METHOD'] !== 'POST') fail(405, 'method');
if (!empty($_POST['website'])) { echo json_encode(['ok' => true]); exit; }   // campo trappola anti-spam
if (empty($_POST['privacy'])) fail(400, 'privacy');

$email = filter_var($_POST['email'] ?? '', FILTER_VALIDATE_EMAIL);
if (!$email) fail(400, 'email');

$clean = function ($v) { return trim(str_replace(["\r", "\n"], ' ', strip_tags((string)$v))); };
$lines = [];
foreach ($_POST as $k => $v) {
    if (in_array($k, ['privacy', 'website'], true) || is_array($v)) continue;
    $val = $k === 'messaggio' || $k === 'message' || $k === 'nachricht' ? trim(strip_tags((string)$v)) : $clean($v);
    if ($val !== '') $lines[] = $clean($k) . ': ' . $val;
}
$lines[] = 'Pagina: ' . $clean($_SERVER['HTTP_REFERER'] ?? '');
$text = implode("\n", $lines);

$subject = 'Richiesta dal sito: ' . $clean($_POST['azienda'] ?? $_POST['company'] ?? $_POST['unternehmen'] ?? '');
$boundary = 'b' . bin2hex(random_bytes(12));
$headers = "From: Sito Rolla <" . FROM . ">\r\nReply-To: $email\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"$boundary\"";

$body = "--$boundary\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n$text\r\n";

$f = null;
foreach (['disegno', 'drawing', 'zeichnung'] as $n) if (!empty($_FILES[$n]['name'])) $f = $_FILES[$n];
if ($f && $f['error'] === UPLOAD_ERR_OK) {
    $ext = strtolower(pathinfo($f['name'], PATHINFO_EXTENSION));
    if (!in_array($ext, ALLOWED, true) || $f['size'] > MAX_BYTES) fail(400, 'file');
    $name = preg_replace('/[^A-Za-z0-9._-]/', '_', $f['name']);
    $body .= "--$boundary\r\nContent-Type: application/octet-stream; name=\"$name\"\r\nContent-Transfer-Encoding: base64\r\n"
           . "Content-Disposition: attachment; filename=\"$name\"\r\n\r\n"
           . chunk_split(base64_encode(file_get_contents($f['tmp_name']))) . "\r\n";
}
$body .= "--$boundary--";

if (!mail(TO, '=?UTF-8?B?' . base64_encode($subject) . '?=', $body, $headers, '-f' . FROM)) fail(500, 'mail');
echo json_encode(['ok' => true]);
