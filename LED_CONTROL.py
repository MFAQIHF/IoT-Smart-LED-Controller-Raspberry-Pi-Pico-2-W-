import network #mengatur WiFi
import socket #internet
import time #atur waktu
from machine import Pin
import _thread #multiasking

SSID = "4592"
PASSWORD = "muhammad123"

LED_PIN = 15     # Kaki Positif LED
SENSOR_PIN = 16  # Kabel OUT Sensor IR


led = Pin(LED_PIN, Pin.OUT)
sensor = Pin(SENSOR_PIN, Pin.IN, Pin.PULL_UP) 

led_state = 0 #catat status led
led.value(0) #menentukan status led fisik 

is_pressed = False #catat status tombol
last_change_time = 0 #catat waktu sensor terakhir ditekan
debounce_delay = 200 #jeda input input sensor

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    #Aktifkan WiFi di Pico dan login ke WiFi
    print("Menghubungkan WiFi...", end="")
    max_wait = 10
    while max_wait > 0:
        if wlan.isconnected():
            break
        max_wait -= 1
        time.sleep(1)
        print(".", end="")
        #memberi batasan percobaan koneksi ke WiFi selama 10 detik 
    if wlan.isconnected():
        ip = wlan.ifconfig()[0]
        print(f"\nWiFi Terhubung! IP Address: {ip}")
        return ip
    else:
        print("\nGagal terhubung ke WiFi")
        return None
        #cek ulang koneksi WiFi dan hasil akhir 
def get_html(status):
    if status == 1:
        state_text = "ON"
        color = "green"
        btn_action = "off"
        btn_label = "OFF"
        btn_class = "button-off"
    else:
        state_text = "OFF"
        color = "red"
        btn_action = "on"
        btn_label = "ON"
        btn_class = "button-on"
        #lampu nyala maka menampilkan ON menyediakan tombol OFF
    html = f"""<!DOCTYPE html>
    <html>
    <head>
        <title>Kendali Lampu Pico</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta http-equiv="refresh" content="2">
        <style>
            body {{ font-family: Arial; text-align: center; margin-top: 50px; background-color: #f0f0f0; }}
            h1 {{ color: #333; }}
            .status {{ font-size: 24px; font-weight: bold; color: {color}; margin-bottom: 20px; }}
            .button {{ padding: 20px 50px; font-size: 24px; text-decoration: none; color: white; border-radius: 10px; border: none; cursor: pointer; display: inline-block; }}
            .button-on {{ background-color: #4CAF50; }}
            .button-off {{ background-color: #f44336; }}
            .card {{ background: white; max-width: 400px; margin: auto; padding: 30px; border-radius: 15px; box-shadow: 0 4px 8px rgba(0,0,0,0.2); }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Kontrol Lampu IoT</h1>
            <p>Status Lampu:</p>
            <div class="status">{state_text}</div>
            <a href="/{btn_action}" class="button {btn_class}">{btn_label}</a>
        </div>
    </body>
    </html>
    """
    return html

def web_server_task(ip):
    import socket 
    
    addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(addr)
    s.listen(5)
    print("Web Server Berjalan di Background...")

    while True:
        try:
            conn, addr = s.accept()
            request = conn.recv(1024) #terima input dari web
            request = str(request) #baca input dari web (/on atau /off)
            
            global led_state
            if '/on' in request:
                led_state = 1
                print("Web: Lampu Dinyalakan")
            elif '/off' in request:
                led_state = 0
                print("Web: Lampu Dimatikan")
            
            # Update Hardware
            led.value(led_state)
            
            response = get_html(led_state)
            conn.send('HTTP/1.1 200 OK\n')
            conn.send('Content-Type: text/html\n')
            conn.send('Connection: close\n\n')
            conn.send(response)
            conn.close()
        except Exception as e:
            print("Web Error:", e)

try:
    ip_address = connect_wifi() #panggil fungsi WiFi
    
    if ip_address:
        # memisahkan web_server_task agar berjalan sendiri
        _thread.start_new_thread(web_server_task, (ip_address,))
        
        print("Silakan buka IP Address di Browser.")
        
        # Loop Sensor Fisik terus berjalan...
        while True:
            reading = sensor.value() #ambil data
            current_time = time.ticks_ms()

            if reading == 0: 
                if not is_pressed and (time.ticks_diff(current_time, last_change_time) > debounce_delay):
                    
                    led_state = 1 - led_state
                    led.value(led_state)
                    print(f"Tombol Fisik: Lampu {led_state}")
                    
                    last_change_time = current_time
                    is_pressed = True
            else:
                is_pressed = False
                
            time.sleep(0.01)

except KeyboardInterrupt:
    print("Program Dihentikan")
