const API_URL = "http://127.0.0.1:8000";

const fallbackCities = [
  { slug: "bogota", nombre: "Bogota", departamento: "Distrito Capital", latitud: 4.710989, longitud: -74.072092, radio_busqueda_km: 10 },
  { slug: "medellin", nombre: "Medellin", departamento: "Antioquia", latitud: 6.244203, longitud: -75.581212, radio_busqueda_km: 10 },
  { slug: "cali", nombre: "Cali", departamento: "Valle del Cauca", latitud: 3.451647, longitud: -76.531985, radio_busqueda_km: 10 },
];

const state = {
  cities: fallbackCities,
  city: fallbackCities[1],
  exact: null,
  useExact: false,
  stores: [],
  results: [],
};

const $ = (selector) => document.querySelector(selector);

const el = {
  access: $("#accessStep"),
  login: $("#loginStep"),
  register: $("#registerStep"),
  welcome: $("#welcomeStep"),
  location: $("#locationStep"),
  app: $("#appStep"),
  showLogin: $("#showLoginButton"),
  showRegister: $("#showRegisterButton"),
  guest: $("#guestButton"),
  loginForm: $("#loginForm"),
  loginEmail: $("#loginEmail"),
  loginPassword: $("#loginPassword"),
  loginMessage: $("#loginMessage"),
  backLogin: $("#backFromLoginButton"),
  registerForm: $("#registerForm"),
  registerName: $("#registerName"),
  registerEmail: $("#registerEmail"),
  registerPassword: $("#registerPassword"),
  registerMessage: $("#registerMessage"),
  backRegister: $("#backFromRegisterButton"),
  startCity: $("#startCitySelect"),
  city: $("#citySelect"),
  continueBtn: $("#continueToLocationButton"),
  selectedCity: $("#selectedCityText"),
  allowExact: $("#allowExactLocationButton"),
  skipExact: $("#skipExactLocationButton"),
  startLocationMessage: $("#startLocationMessage"),
  cityMode: $("#cityModeButton"),
  exactMode: $("#exactModeButton"),
  topCityName: $("#topCityName"),
  form: $("#searchForm"),
  input: $("#medicineInput"),
  sort: $("#sortSelect"),
  searchButton: $("#searchButton"),
  resultMessage: $("#resultMessage"),
  results: $("#results"),
  mapFrame: $("#mapFrame"),
  markers: $("#mapMarkers"),
  userMarker: $("#userMarker"),
};

function showStep(name) {
  ["access", "login", "register", "welcome", "location", "app"].forEach((key) => {
    el[key].classList.toggle("hidden", key !== name);
  });
}

function center() {
  if (state.useExact && state.exact) return state.exact;
  return { latitud: state.city.latitud, longitud: state.city.longitud };
}

function mapPoints() {
  return state.results.length ? state.results.slice(0, 3) : state.stores;
}

function money(value) {
  if (value == null) return "Sin precio";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(value);
}

function cleanName(name) {
  return (name || "Drogueria")
    .replace(/^drogueria\s+/i, "")
    .replace(/[_-]/g, " ")
    .trim()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function updateMap() {
  const c = center();
  el.mapFrame.src = `https://maps.google.com/maps?q=${c.latitud},${c.longitud}&z=14&output=embed`;
  el.userMarker.textContent = state.useExact ? "Tu ubicacion" : "Centro";
  el.markers.innerHTML = "";

  const points = mapPoints()
    .map((point) => ({ ...point, la: Number(point.latitud), lo: Number(point.longitud) }))
    .filter((point) => Number.isFinite(point.la) && Number.isFinite(point.lo));

  const lats = [Number(c.latitud), ...points.map((point) => point.la)];
  const lons = [Number(c.longitud), ...points.map((point) => point.lo)];
  let minLa = Math.min(...lats);
  let maxLa = Math.max(...lats);
  let minLo = Math.min(...lons);
  let maxLo = Math.max(...lons);

  const padLa = Math.max((maxLa - minLa) * 0.25, 0.015);
  const padLo = Math.max((maxLo - minLo) * 0.25, 0.015);
  minLa -= padLa;
  maxLa += padLa;
  minLo -= padLo;
  maxLo += padLo;

  const position = (lat, lon) => ({
    left: `${Math.min(96, Math.max(4, ((lon - minLo) / (maxLo - minLo)) * 100))}%`,
    top: `${Math.min(92, Math.max(8, ((maxLa - lat) / (maxLa - minLa)) * 100))}%`,
  });

  const userPosition = points.length ? position(Number(c.latitud), Number(c.longitud)) : { left: "50%", top: "50%" };
  el.userMarker.style.left = userPosition.left;
  el.userMarker.style.top = userPosition.top;

  points.forEach((point) => {
    const marker = document.createElement("span");
    const markerPosition = position(point.la, point.lo);
    marker.className = "pharmacy";
    marker.textContent = "+";
    marker.title = cleanName(point.nombre);
    marker.style.left = markerPosition.left;
    marker.style.top = markerPosition.top;
    el.markers.appendChild(marker);
  });
}

function resultCard(result) {
  const distance = result.distancia_km != null ? `<strong>${result.distancia_km} km</strong>` : "";
  const price = `<strong>${money(result.precio)}</strong>`;
  const stock = result.stock ? `<strong>${result.stock} und</strong>` : "";
  const medicine = result.medicamento_nombre || "Medicamento buscado";
  const badgeClass = result.disponible ? "badge-ok" : "badge-warn";
  const badgeText = result.disponible ? "Disponible" : "Sin stock confirmado";

  return `
    <div class="card-head">
      <h3 title="${cleanName(result.nombre)}">${cleanName(result.nombre)}</h3>
      <span class="${badgeClass}">${badgeText}</span>
    </div>
    <p class="address">${result.direccion || "Direccion por confirmar"}</p>
    <p class="medicine">${medicine}</p>
    <div class="metrics">${[distance, price, stock].filter(Boolean).join("")}</div>
  `;
}

function renderResults() {
  el.results.innerHTML = "";
  if (!state.results.length) {
    el.results.innerHTML = `<div class="empty">${state.stores.length ? "El mapa muestra droguerias cercanas. Busca un medicamento para ver las 3 mejores opciones." : "Aun no hay droguerias para mostrar."}</div>`;
    updateMap();
    return;
  }

  state.results.slice(0, 3).forEach((result) => {
    const article = document.createElement("article");
    article.className = "result-card";
    article.innerHTML = resultCard(result);
    el.results.appendChild(article);
  });
  updateMap();
}

function setMode(exact) {
  state.useExact = exact;
  el.cityMode.classList.toggle("active", !exact);
  el.topCityName.textContent = state.city.nombre;
  updateMap();
}

async function loadStores() {
  const c = center();
  el.resultMessage.textContent = "Buscando droguerias cercanas...";

  try {
    const params = new URLSearchParams({
      latitud: c.latitud,
      longitud: c.longitud,
      radio_km: state.city.radio_busqueda_km || 10,
      limite: 8,
      guardar: true,
    });
    const response = await fetch(`${API_URL}/api/v1/droguerias/cercanas?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudieron cargar droguerias cercanas");

    state.stores = data || [];
    state.results = [];
    el.resultMessage.textContent = state.stores.length
      ? `Se encontraron ${state.stores.length} droguerias cercanas en ${state.city.nombre}.`
      : "No se encontraron droguerias cercanas.";
  } catch (error) {
    state.stores = [];
    el.resultMessage.textContent = error.message;
  }

  renderResults();
}

function askExact(fromStart = false) {
  const target = fromStart ? el.startLocationMessage : el.resultMessage;
  if (!navigator.geolocation) {
    target.textContent = "Tu navegador no permite ubicacion exacta.";
    if (fromStart) openApp(false);
    return;
  }

  target.textContent = "Solicitando permiso de ubicacion...";
  navigator.geolocation.getCurrentPosition(
    (position) => {
      state.exact = {
        latitud: position.coords.latitude,
        longitud: position.coords.longitude,
      };
      if (fromStart) openApp(true);
      else {
        setMode(true);
        loadStores();
      }
    },
    () => {
      target.textContent = "No se pudo obtener ubicacion exacta. Usaremos la ciudad.";
      if (fromStart) openApp(false);
    },
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
  );
}

function openApp(exact) {
  setMode(exact);
  showStep("app");
  loadStores();
}

async function login(event) {
  event.preventDefault();
  el.loginMessage.textContent = "Validando...";
  try {
    const response = await fetch(`${API_URL}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        correo_electronico: el.loginEmail.value.trim(),
        "contraseña": el.loginPassword.value,
      }),
    });
    if (!response.ok) throw new Error("No se pudo iniciar sesion");
    showStep("welcome");
  } catch (error) {
    el.loginMessage.textContent = error.message;
  }
}

async function register(event) {
  event.preventDefault();
  el.registerMessage.textContent = "Creando cuenta...";
  try {
    const response = await fetch(`${API_URL}/api/v1/auth/registro`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        correo_electronico: el.registerEmail.value.trim(),
        nombre_completo: el.registerName.value.trim(),
        "contraseña": el.registerPassword.value,
        rol: "paciente",
      }),
    });
    if (!response.ok) throw new Error("No se pudo crear la cuenta");
    showStep("login");
  } catch (error) {
    el.registerMessage.textContent = error.message;
  }
}

function renderCities() {
  el.city.innerHTML = "";
  el.startCity.innerHTML = "";

  state.cities.forEach((city) => {
    const option = document.createElement("option");
    option.value = city.slug;
    option.textContent = `${city.nombre} - ${city.departamento}`;
    el.city.appendChild(option);
    el.startCity.appendChild(option.cloneNode(true));
  });

  el.city.value = state.city.slug;
  el.startCity.value = state.city.slug;
  el.topCityName.textContent = state.city.nombre;
}

async function search(event) {
  event.preventDefault();
  const query = el.input.value.trim();
  if (!query) {
    el.resultMessage.textContent = "Escribe el medicamento que necesitas.";
    return;
  }

  el.searchButton.disabled = true;
  el.searchButton.textContent = "...";
  el.resultMessage.textContent = `Buscando "${query}" en ${state.city.nombre}...`;

  const payload = {
    consulta: query,
    ciudad: state.useExact ? undefined : state.city.slug,
    latitud: state.useExact ? state.exact?.latitud : undefined,
    longitud: state.useExact ? state.exact?.longitud : undefined,
    distancia_maxima_km: state.city.radio_busqueda_km || 10,
    ordenar_por: el.sort.value,
  };

  try {
    const response = await fetch(`${API_URL}/api/v1/busqueda/medicamentos`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudo buscar.");

    state.results = data.resultados || [];
    el.resultMessage.textContent = `${state.city.nombre}: ${data.mensaje || "Busqueda completada."}`;
  } catch (error) {
    state.results = [];
    el.resultMessage.textContent = error.message;
  }

  el.searchButton.disabled = false;
  el.searchButton.innerHTML = "&#128269;";
  renderResults();
}

async function init() {
  try {
    const response = await fetch(`${API_URL}/api/v1/app/inicio`);
    const data = await response.json();
    if (response.ok) {
      state.cities = data.widget_ciudad.ciudades;
      state.city = data.widget_ciudad.ciudad_predeterminada;
    }
  } catch {}

  renderCities();
  renderResults();
  showStep("access");
}

el.showLogin.onclick = () => showStep("login");
el.showRegister.onclick = () => showStep("register");
el.guest.onclick = () => showStep("welcome");
el.backLogin.onclick = () => showStep("access");
el.backRegister.onclick = () => showStep("access");
el.loginForm.onsubmit = login;
el.registerForm.onsubmit = register;
el.startCity.onchange = () => {
  state.city = state.cities.find((city) => city.slug === el.startCity.value);
  el.city.value = state.city.slug;
  el.topCityName.textContent = state.city.nombre;
};
el.city.onchange = () => {
  state.city = state.cities.find((city) => city.slug === el.city.value);
  el.startCity.value = state.city.slug;
  setMode(false);
  loadStores();
};
el.continueBtn.onclick = () => {
  el.selectedCity.textContent = `Ciudad seleccionada: ${state.city.nombre}. Puedes usar tu ubicacion exacta o continuar con esta ciudad.`;
  showStep("location");
};
el.allowExact.onclick = () => askExact(true);
el.skipExact.onclick = () => openApp(false);
el.cityMode.onclick = () => el.city.focus();
el.exactMode.onclick = () => askExact(false);
el.form.onsubmit = search;

init();
