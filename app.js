const API_URL = "http://127.0.0.1:8000";

function sendNavigationLog(eventType, toTarget) {
    const fromPage = window.location.pathname.split("/").pop() || "index.html";
    const payload = JSON.stringify({
        event_type: eventType,
        from_page: fromPage,
        to_target: toTarget
    });

    if (navigator.sendBeacon) {
        const blob = new Blob([payload], { type: "application/json" });
        navigator.sendBeacon(API_URL + "/logs/navigation", blob);
    } else {
        fetch(API_URL + "/logs/navigation", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: payload,
            keepalive: true
        }).catch(() => {});
    }
}

async function loadFleetFromDB() {
    const fleetGrid = document.getElementById("fleet-grid");
    if (!fleetGrid) return;

    try {
        const res = await fetch(API_URL + "/fleet");
        const data = await res.json();
        fleetGrid.innerHTML = "";

        if (!data.fleet || data.fleet.length === 0) {
            fleetGrid.innerHTML = `<p style="text-align:center; grid-column: 1 / -1; color: #64748B;">В таблице fleet пока нет записей</p>`;
            return;
        }

        data.fleet.forEach(item => {
            const card = document.createElement("div");
            card.className = "aircraft-card";
            card.innerHTML = `
                <div class="aircraft-image">
                    <span class="availability">${item.badge}</span>
                    <img src="${item.image_path}" alt="${item.model}">
                </div>
                <h3>${item.model}</h3>
                <div class="pax-capacity">
                    <span class="pax-label">${item.pax_capacity}</span>
                </div>
                <div class="aircraft-details">
                    <p><strong>Range:</strong> ${item.flight_range}</p>
                    <p><strong>Key Route:</strong> ${item.key_route}</p>
                    <p><strong>Engines:</strong> ${item.engines}</p>
                </div>
            `;
            fleetGrid.appendChild(card);
        });
    } catch (err) {
        fleetGrid.innerHTML = `<p style="text-align:center; grid-column: 1 / -1; color: #DC2626;">Ошибка подключения к FastAPI (127.0.0.1:8000)</p>`;
    }
}

function buildFilterQueryString() {
    const params = new URLSearchParams();
    const idEl = document.getElementById("filter-id");
    if (!idEl) return "";

    const flightId = idEl.value.trim();
    const search = document.getElementById("filter-search").value.trim();
    const status = document.getElementById("filter-status").value;
    const flightDate = document.getElementById("filter-date").value;
    const minPax = document.getElementById("filter-min-pax").value.trim();
    const maxPax = document.getElementById("filter-max-pax").value.trim();
    const sortBy = document.getElementById("sort-by").value;

    if (flightId) params.append("flight_id", flightId);
    if (search) params.append("search", search);
    if (status) params.append("status", status);
    if (flightDate) params.append("flight_date", flightDate);
    if (minPax !== "") params.append("min_pax", minPax);
    if (maxPax !== "") params.append("max_pax", maxPax);
    if (sortBy) params.append("sort_by", sortBy);

    const qs = params.toString();
    return qs ? "?" + qs : "";
}

async function loadFlights() {
    const tbody = document.getElementById("flights-body");
    if (!tbody) return;

    const statusEl = document.getElementById("sync-status");
    try {
        const queryString = buildFilterQueryString();
        const res = await fetch(API_URL + "/flights" + queryString);
        const data = await res.json();

        document.getElementById("stat-total").textContent = data.total_flights;
        document.getElementById("stat-passengers").textContent = Number(data.total_passengers).toLocaleString("ru-RU");
        document.getElementById("stat-delayed").textContent = data.delayed_count;
        document.getElementById("stat-load").textContent = data.average_load + "%";
        if (statusEl && statusEl.textContent.startsWith("Нет связи")) {
            statusEl.textContent = "Подключено к FastAPI";
        }

        tbody.innerHTML = "";
        if (!data.flights || data.flights.length === 0) {
            tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding: 24px; color: #64748B;">По выбранным фильтрам в PostgreSQL рейсов не найдено</td></tr>`;
            return;
        }

        data.flights.forEach(f => {
            const badgeClass = f.status.replace(" ", "-");
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>#${f.id}</strong></td>
                <td><strong>${f.flight_code}</strong></td>
                <td>${f.aircraft}</td>
                <td>${f.route}</td>
                <td><strong>${f.departure_time}</strong></td>
                <td>${f.passengers} чел.</td>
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
                    <button type="button" class="occ-btn danger" onclick="deleteFlight(${f.id})">Удалить</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        if (statusEl) {
            statusEl.textContent = "Нет связи с FastAPI (127.0.0.1:8000)";
        }
    }
}

function applyFilters() {
    loadFlights();
}

function resetAllFilters() {
    document.getElementById("filter-id").value = "";
    document.getElementById("filter-search").value = "";
    document.getElementById("filter-status").value = "";
    document.getElementById("filter-date").value = "";
    document.getElementById("filter-min-pax").value = "";
    document.getElementById("filter-max-pax").value = "";
    document.getElementById("sort-by").value = "time_asc";
    loadFlights();
}

async function downloadBackendCSV() {
    const statusEl = document.getElementById("sync-status");
    const queryString = buildFilterQueryString();
    sendNavigationLog("EXPORT_CSV", "/flights/export" + queryString);
    try {
        const res = await fetch(API_URL + "/flights/export" + queryString);
        if (!res.ok) {
            if (statusEl) statusEl.textContent = "Ошибка выгрузки CSV";
            return;
        }
        const csvBlob = await res.blob();
        const url = window.URL.createObjectURL(csvBlob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "air_astana_schedule.csv";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
        if (statusEl) statusEl.textContent = "CSV-отчёт скачан";
    } catch (err) {
        if (statusEl) statusEl.textContent = "Сервер FastAPI не запущен";
    }
}

function exportFilteredCSV() {
    downloadBackendCSV();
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
    const statusEl = document.getElementById("sync-status");
    const rawDt = document.getElementById("in-datetime").value;
    const formattedDt = rawDt ? rawDt.replace("T", " ") : "2026-12-07 15:30";

    const payload = {
        flight_code: document.getElementById("in-code").value.trim() || "KC101",
        aircraft: document.getElementById("in-aircraft").value.trim() || "Airbus A321neo",
        route: document.getElementById("in-route").value.trim() || "NQZ - ALA",
        departure_time: formattedDt,
        passengers: Number(document.getElementById("in-passengers").value || 165),
        status: document.getElementById("in-status").value
    };

    try {
        const res = await fetch(API_URL + "/flights", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            if (statusEl) statusEl.textContent = "Рейс " + payload.flight_code + " сохранён";
            loadFlights();
        }
    } catch (err) {
        if (statusEl) statusEl.textContent = "Ошибка сохранения рейса";
    }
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

document.addEventListener("DOMContentLoaded", () => {
    const currentPage = window.location.pathname.split("/").pop() || "index.html";
    sendNavigationLog("PAGE_OPEN", currentPage);

    document.addEventListener("click", (e) => {
        const link = e.target.closest("a");
        if (!link) return;
        const href = link.getAttribute("href") || "";
        if (!href || href.startsWith("#")) return;

        const isExternal = href.startsWith("http://") || href.startsWith("https://");
        sendNavigationLog(isExternal ? "EXTERNAL_EXIT" : "INTERNAL_NAV", href);
    });

    window.addEventListener("beforeunload", () => {
        sendNavigationLog("PAGE_LEAVE", currentPage);
    });

    loadFleetFromDB();
    loadFlights();
});