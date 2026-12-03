const API_URL = "http://127.0.0.1:8000";
let onlyDelayed = false;

async function loadFlights() {
    const statusEl = document.getElementById("sync-status");
    try {
        const res = await fetch(API_URL + "/flights");
        const data = await res.json();

        const selectedDate = document.getElementById("filter-date").value;
        let list = data.flights;

        if (selectedDate) {
            list = list.filter(f => f.departure_time && f.departure_time.startsWith(selectedDate));
        }
        if (onlyDelayed) {
            list = list.filter(f => f.status.toLowerCase() === "delayed");
        }

        const filteredPassengers = list.reduce((sum, f) => sum + Number(f.passengers || 0), 0);
        const filteredDelayed = list.filter(f => f.status.toLowerCase() === "delayed").length;

        document.getElementById("stat-total").textContent = list.length;
        document.getElementById("stat-passengers").textContent = filteredPassengers;
        document.getElementById("stat-delayed").textContent = filteredDelayed;

        const tbody = document.getElementById("flights-body");
        tbody.innerHTML = "";

        list.forEach(f => {
            const badgeClass = f.status.replace(" ", "-");
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${f.id}</td>
                <td><strong>${f.flight_code}</strong></td>
                <td>${f.aircraft}</td>
                <td>${f.route}</td>
                <td><strong>${f.departure_time}</strong></td>
                <td>${f.passengers}</td>
                <td><span class="badge ${badgeClass}">${f.status}</span></td>
                <td>
                    <select class="status-select" onchange="updateStatus(${f.id}, this.value)">
                        <option value="">Статус...</option>
                        <option value="On Time">On Time</option>
                        <option value="Boarding">Boarding</option>
                        <option value="In Flight">In Flight</option>
                        <option value="Delayed">Delayed</option>
                        <option value="Landed">Landed</option>
                    </select>
                    <button class="occ-btn danger" onclick="deleteFlight(${f.id})">Удалить</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        statusEl.textContent = "Нет связи с FastAPI (127.0.0.1:8000)";
    }
}

async function syncAviationstack() {
    const statusEl = document.getElementById("sync-status");
    statusEl.textContent = "Запрос к Aviationstack...";
    try {
        const res = await fetch(API_URL + "/flights/sync", { method: "POST" });
        const info = await res.json();
        if (res.ok) {
            statusEl.textContent = "Загружено рейсов: " + info.synced;
            loadFlights();
        } else {
            statusEl.textContent = "Ошибка: " + (info.detail || "неизвестно");
        }
    } catch (err) {
        statusEl.textContent = "Сервер FastAPI не запущен";
    }
}

async function addFlight() {
    const rawDt = document.getElementById("in-datetime").value;
    const formattedDt = rawDt ? rawDt.replace("T", " ") : "2026-12-02 14:00";

    const payload = {
        flight_code: document.getElementById("in-code").value || "KC101",
        aircraft: document.getElementById("in-aircraft").value || "Airbus A321neo",
        route: document.getElementById("in-route").value || "NQZ - ALA",
        departure_time: formattedDt,
        passengers: Number(document.getElementById("in-passengers").value || 165),
        status: document.getElementById("in-status").value
    };

    await fetch(API_URL + "/flights", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    loadFlights();
}

async function updateStatus(id, newStatus) {
    if (!newStatus) return;
    await fetch(API_URL + `/flights/${id}/status`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: newStatus })
    });
    loadFlights();
}

async function deleteFlight(id) {
    await fetch(API_URL + `/flights/${id}`, { method: "DELETE" });
    loadFlights();
}

function clearDateFilter() {
    document.getElementById("filter-date").value = "";
    loadFlights();
}

function toggleDelayed() {
    onlyDelayed = !onlyDelayed;
    loadFlights();
}

document.addEventListener("DOMContentLoaded", () => {
    loadFlights();
});