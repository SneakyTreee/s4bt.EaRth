/* shared by the overview, detail and manage pages */

const DRY_AT = 20;
const WET_AT = 90;
/* sensors report once an hour, two missed readings in a row count as offline */
const STALE_AFTER_MIN = 150;

/* readings come from plantScan.py (res.json names) or straight from a sensor (data.json names) */
function readingValues(reading){
    const num = (...keys) => {
        for(const key of keys){
            if(reading[key] !== undefined && reading[key] !== null && reading[key] !== "") return Number(reading[key]);
        }
        return NaN;
    };
    return {
        moisture: num("soil_moisture", "soil_percent"),
        raw: num("soil_moisture_raw", "soil_raw"),
        temperature: num("temperature"),
        humidity: num("humidity", "air_humidity"),
        battery: num("battery", "battery_voltage"),
    };
}

function minutesSince(iso){
    const time = new Date(iso).getTime();
    return isNaN(time) ? Infinity : (Date.now() - time) / 60000;
}

function plantState(reading){
    if(!reading) return { key:"nodata", label:"No data" };
    if(minutesSince(reading.received_at) > STALE_AFTER_MIN) return { key:"stale", label:"Offline" };

    // by percent only, the raw scale runs the other way in plantScan.py (high raw is dry)
    const { moisture } = readingValues(reading);
    if(isNaN(moisture)) return { key:"nodata", label:"No data" };
    if(moisture >= WET_AT) return { key:"wet", label:"Too wet" };
    if(moisture <= DRY_AT) return { key:"dry", label:"Too dry" };
    return { key:"healthy", label:"Healthy" };
}

function timeAgo(iso){
    const mins = minutesSince(iso);
    if(!isFinite(mins)) return "--";
    const secs = Math.max(0, Math.floor(mins * 60));
    if(secs < 2) return "just now";
    if(secs < 60) return secs + " s ago";
    if(mins < 60) return Math.floor(mins) + " min ago";
    if(mins < 60 * 24) return Math.floor(mins / 60) + " h ago";
    return Math.floor(mins / 60 / 24) + " d ago";
}

function setLive(ok){
    const live = document.getElementById("live");
    if(!live) return;
    live.classList.toggle("offline", !ok);
    document.getElementById("liveText").textContent = ok ? "Live sensor data" : "Connection lost";
}

async function api(method, url, body){
    const response = await fetch(url, {
        method,
        cache:"no-store",
        headers: body ? { "Content-Type":"application/json" } : {},
        body: body ? JSON.stringify(body) : undefined,
    });
    const data = response.status === 204 ? null : await response.json();
    if(!response.ok){
        const error = new Error((data && data.error) || "Request failed");
        error.status = response.status;
        error.field = data && data.field;
        throw error;
    }
    return data;
}
