import getData
import time
import json

    
    
def postRes():
    
    info = {
        "text":text,
        "device_id": device,
        "soil_raw": value,
        "soil_percent": value_percent,
        "temperature": temperature,
        "humidity": humidity,
        "battery": battery,
        "watering_status": watering,
        "last_watered": last_watered,
        "timestamp": timestamp
}
    
    
    
    with open('res.json',"w") as file:
        json.dump(info,file ,indent=4,ensure_ascii=False)
        
    
TEXTS = {
    "wueste": (
        "🚨 {name} ist extrem trocken! "
        "Die Bodenfeuchtigkeit ist kritisch niedrig. "
        "Bitte die Pflanze sofort gründlich gießen, um Trockenschäden zu vermeiden."
    ),
    "trocken": (
        "⚠️ {name} benötigt dringend Wasser. "
        "Die Erde ist zu trocken und die Pflanze sollte möglichst bald gegossen werden, "
        "damit sie gesund bleibt."
    ),
    "normal": (
        "✅ {name} geht es hervorragend. "
        "Die Bodenfeuchtigkeit ist optimal und die Pflanze befindet sich in einem gesunden Zustand. "
        "Im Moment ist kein Gießen erforderlich."
    ),
    "feucht": (
        "💧 {name} hat aktuell ausreichend Wasser. "
        "Die Erde ist etwas feuchter als ideal. Bitte vor dem nächsten Gießen warten, "
        "damit die Wurzeln nicht zu nass werden."
    ),
    "wasser": (
        "🌊 {name} hat deutlich zu viel Wasser. "
        "Die Erde ist stark durchnässt. Bitte vorerst nicht mehr gießen und überschüssiges Wasser "
        "ablaufen lassen, um Staunässe und Wurzelfäule zu verhindern."
    ),
}


def status_text(name, value):
    """German status text for a raw soil reading, None when the value is out of range"""
    if value >= 3500:
        key = "wueste"
    elif 3000 <= value < 3500:
        key = "trocken"
    elif 1800 <= value < 3000:
        key = "normal"
    elif 900 <= value < 1800:
        key = "feucht"
    elif 0 <= value < 900:
        key = "wasser"
    else:
        return None
    return TEXTS[key].format(name=name)


def status_text_percent(name, percent):
    """the same texts for a calibrated moisture percentage, used for sensors set up on the website"""
    if percent <= 10:
        key = "wueste"
    elif percent <= 20:
        key = "trocken"
    elif percent < 75:
        key = "normal"
    elif percent < 90:
        key = "feucht"
    else:
        key = "wasser"
    return TEXTS[key].format(name=name)


###############################################
    
    
def start():    
    while True:
        try:
            
            data=getData.getData()

            
            global name       
            global device 
            global value
            global value_percent
            global temperature
            global humidity
            global battery
            global watering
            global last_watered
            global timestamp
            global info

              
            device = data["device-id"]
            name = data["plant_name"]
            value = data["soil_moisture_raw"]
            value_percent = data["soil_moisture"]
            temperature = data["temperature"]
            humidity = data["air_humidity"]
            battery = data["battery_voltage"]
            watering = data["watering_required"]
            last_watered = data["last_watered"]
            timestamp = data["timestamp"]
            
            
  
            #time.sleep(300 * 3) # 15 min
            time.sleep(2)

            global text
            text = status_text(name, value)
            if text:
                postRes()
                
                
        except Exception as error:
            print(error)
            
            


    

if __name__ == "__main__":
    start()
