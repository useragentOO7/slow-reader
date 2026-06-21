import os
import sys
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
import asyncio
import edge_tts

PORT = int(os.environ.get("PORT", 8000))

# Ordbok för att justera uttal fonetiskt
PRONUNCIATION_OVERRIDES = {
    "är": "ähr",
    "Är": "Ähr",
    "det": "de",
    "Det": "De"
}

class TTSRequestHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == '/api/tts':
            query = urllib.parse.parse_qs(parsed_url.query)
            word = query.get('word', [''])[0]
            if not word:
                self.send_error(400, "Missing 'word' parameter")
                return

            cache_dir = os.path.join(os.getcwd(), 'cache')
            os.makedirs(cache_dir, exist_ok=True)
            
            # Skapa ett säkert filnamn baserat på originalordet
            safe_word = "".join([c for c in word if c.isalnum() or c in (' ', '-', '_')]).rstrip()
            if not safe_word:
                safe_word = "empty"
            
            filename = f"{safe_word}.mp3"
            filepath = os.path.join(cache_dir, filename)

            # Justera uttalet om ordet finns i vår ordbok
            # Vi rensar bort skiljetecken för att matcha ordet korrekt
            clean_word = word.strip(".,?!:;\"'")
            tts_word = word
            if clean_word in PRONUNCIATION_OVERRIDES:
                # Ersätt bara själva ordet men behåll eventuella skiljetecken
                tts_word = word.replace(clean_word, PRONUNCIATION_OVERRIDES[clean_word])

            # Om filen inte redan finns, ladda ner den
            if not os.path.exists(filepath):
                voice = "sv-SE-MattiasNeural"
                communicate = edge_tts.Communicate(tts_word, voice)
                asyncio.run(communicate.save(filepath))

            # Skicka filen till webbläsaren
            try:
                with open(filepath, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'audio/mpeg')
                self.send_header('Content-Length', str(len(content)))
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_error(500, f"Error generating/serving TTS: {str(e)}")
            return
        
        super().do_GET()

def run():
    print(f"Starting custom TTS server on port {PORT}...")
    server = HTTPServer(('0.0.0.0', PORT), TTSRequestHandler)
    server.serve_forever()

if __name__ == '__main__':
    run()
