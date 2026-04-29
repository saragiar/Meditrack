const LOCAL_API_URL = "http://127.0.0.1:8000";
const API_URL = window.MEDITRACK_API_URL
  || (
    window.location.protocol === "file:"
      ? LOCAL_API_URL
      : (["127.0.0.1", "localhost"].includes(window.location.hostname) && window.location.port === "3000"
          ? LOCAL_API_URL
          : window.location.origin)
  );

const fallbackCities = [
  { slug: "bogota", nombre: "Bogota", departamento: "Distrito Capital", latitud: 4.710989, longitud: -74.072092, radio_busqueda_km: 10 },
  { slug: "medellin", nombre: "Medellin", departamento: "Antioquia", latitud: 6.244203, longitud: -75.581212, radio_busqueda_km: 10 },
  { slug: "marinilla", nombre: "Marinilla", departamento: "Antioquia", latitud: 6.17358, longitud: -75.33621, radio_busqueda_km: 8 },
  { slug: "rionegro", nombre: "Rionegro", departamento: "Antioquia", latitud: 6.15515, longitud: -75.37371, radio_busqueda_km: 8 },
  { slug: "cali", nombre: "Cali", departamento: "Valle del Cauca", latitud: 3.451647, longitud: -76.531985, radio_busqueda_km: 10 },
];

const state = {
  cities: fallbackCities,
  city: fallbackCities[1],
  exact: null,
  useExact: false,
  stores: [],
  results: [],
  availableMedicines: [],
  adminToken: "",
  adminMedicines: [],
  adminStores: [],
  adminInventoryItems: [],
  editingInventoryId: null,
  mapProvider: "openstreetmap",
  adminSyncedCity: "",
};

const $ = (selector) => document.querySelector(selector);

const el = {
  access: $("#accessStep"),
  login: $("#loginStep"),
  register: $("#registerStep"),
  welcome: $("#welcomeStep"),
  location: $("#locationStep"),
  app: $("#appStep"),
  admin: $("#adminStep"),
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
  backWelcome: $("#backFromWelcomeButton"),
  startCity: $("#startCitySelect"),
  city: $("#citySelect"),
  continueBtn: $("#continueToLocationButton"),
  allowExact: $("#allowExactLocationButton"),
  startLocationMessage: $("#startLocationMessage"),
  cityMode: $("#cityModeButton"),
  exactMode: $("#exactModeButton"),
  topCityName: $("#topCityName"),
  form: $("#searchForm"),
  input: $("#medicineInput"),
  sort: $("#sortSelect"),
  searchButton: $("#searchButton"),
  resultMessage: $("#resultMessage"),
  resultTitle: $("#resultTitle"),
  results: $("#results"),
  mapFrame: $("#mapFrame"),
  markers: $("#mapMarkers"),
  userMarker: $("#userMarker"),
  adminLogout: $("#adminLogoutButton"),
  metricItems: $("#metricItems"),
  metricAvailable: $("#metricAvailable"),
  metricValue: $("#metricValue"),
  medicineAdminForm: $("#medicineAdminForm"),
  medicineAdminMessage: $("#medicineAdminMessage"),
  inventoryAdminForm: $("#inventoryAdminForm"),
  inventoryAdminMessage: $("#inventoryAdminMessage"),
  inventoryFormTitle: $("#inventoryFormTitle"),
  inventorySelectionHelp: $("#inventorySelectionHelp"),
  resetInventoryFormButton: $("#resetInventoryFormButton"),
  adminMedicineList: $("#adminMedicineList"),
  adminStoreList: $("#adminStoreList"),
  adminInventoryList: $("#adminInventoryList"),
  adminMedicineTitle: $("#adminMedicineTitle"),
  adminStoreTitle: $("#adminStoreTitle"),
  adminStoreSyncMessage: $("#adminStoreSyncMessage"),
  adminAlerts: $("#adminAlerts"),
  refreshAdmin: $("#refreshAdminButton"),
  dedupeStoresButton: $("#dedupeStoresButton"),
  rebuildStoreNamesButton: $("#rebuildStoreNamesButton"),
  syncStoresButton: $("#syncStoresButton"),
  adminSyncCitySelect: $("#adminSyncCitySelect"),
  adminMedicineFilter: $("#adminMedicineFilter"),
  adminStoreFilter: $("#adminStoreFilter"),
  adminInventoryFilter: $("#adminInventoryFilter"),
  adminNombreComercial: $("#adminNombreComercial"),
  adminNombreGenerico: $("#adminNombreGenerico"),
  adminPrincipioActivo: $("#adminPrincipioActivo"),
  adminConcentracion: $("#adminConcentracion"),
  adminForma: $("#adminForma"),
  adminLaboratorio: $("#adminLaboratorio"),
  adminStoreCitySelect: $("#adminStoreCitySelect"),
  adminDrogueriaId: $("#adminDrogueriaId"),
  adminMedicamentoId: $("#adminMedicamentoId"),
  adminCantidad: $("#adminCantidad"),
  adminPrecio: $("#adminPrecio"),
  adminLote: $("#adminLote"),
};

function showStep(name) {
  ["access", "login", "register", "welcome", "location", "app", "admin"].forEach((key) => {
    if (el[key]) {
      el[key].classList.toggle("hidden", key !== name);
    }
  });
}

function clearLoginForm() {
  el.loginEmail.value = "";
  el.loginPassword.value = "";
  el.loginMessage.textContent = "";
}

function clearRegisterForm() {
  el.registerName.value = "";
  el.registerEmail.value = "";
  el.registerPassword.value = "";
  el.registerMessage.textContent = "";
}

function openWelcomeSelection() {
  state.useExact = false;
  state.exact = null;
  el.startLocationMessage.textContent = "Puedes elegir una ciudad o permitir tu ubicacion para ver droguerias cercanas.";
  showStep("welcome");
}

function adminHeaders() {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${state.adminToken}`,
  };
}

function normalizeRole(role) {
  if (role == null) return "";
  if (typeof role === "object") return String(role.value || role.name || "").toLowerCase();
  return String(role).toLowerCase().replace("rolusuario.", "");
}

function roleFromToken(token) {
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return normalizeRole(payload.rol);
  } catch {
    return "";
  }
}

function asList(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.value)) return data.value;
  if (Array.isArray(data?.resultados)) return data.resultados;
  if (Array.isArray(data?.items)) return data.items;
  return [];
}

function apiMessage(data, fallback) {
  if (!data) return fallback;
  if (typeof data.detail === "string") return fixEncoding(data.detail);
  if (Array.isArray(data.detail) && data.detail.length) {
    const first = data.detail[0];
    if (typeof first === "string") return fixEncoding(first);
    if (first?.msg) return fixEncoding(first.msg);
  }
  if (typeof data.message === "string") return fixEncoding(data.message);
  if (typeof data.mensaje === "string") return fixEncoding(data.mensaje);
  return fallback;
}

function center() {
  if (state.useExact && state.exact) return state.exact;
  return { latitud: state.city.latitud, longitud: state.city.longitud };
}

function distanceKm(lat1, lon1, lat2, lon2) {
  const toRad = (value) => (value * Math.PI) / 180;
  const earthRadiusKm = 6371;
  const deltaLat = toRad(lat2 - lat1);
  const deltaLon = toRad(lon2 - lon1);
  const a = Math.sin(deltaLat / 2) ** 2
    + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(deltaLon / 2) ** 2;
  return earthRadiusKm * (2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)));
}

function usingExactLocation() {
  return Boolean(state.useExact && state.exact);
}

function currentAreaTitle() {
  return usingExactLocation() ? "Ubicacion exacta" : state.city.nombre;
}

function nearestKnownCity(location) {
  if (!location) return null;
  const exactLat = Number(location.latitud);
  const exactLon = Number(location.longitud);
  if (!Number.isFinite(exactLat) || !Number.isFinite(exactLon)) return null;

  let closestCity = null;
  let closestDistance = Number.POSITIVE_INFINITY;

  state.cities.forEach((city) => {
    const cityLat = Number(city.latitud);
    const cityLon = Number(city.longitud);
    if (!Number.isFinite(cityLat) || !Number.isFinite(cityLon)) return;

    const distance = distanceKm(exactLat, exactLon, cityLat, cityLon);
    if (distance < closestDistance) {
      closestDistance = distance;
      closestCity = city;
    }
  });

  return closestCity;
}

function syncCitySelectors() {
  if (!state.city?.slug) return;
  el.city.value = state.city.slug;
  el.startCity.value = state.city.slug;
  el.adminSyncCitySelect.value = state.city.slug;
}

function mapPoints() {
  return state.results.length ? state.results.slice(0, 3) : state.stores.slice(0, 3);
}

function money(value) {
  if (value == null) return "Sin precio";
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(value);
}

function escapeHtml(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function fixEncoding(value) {
  return String(value || "")
    .replaceAll("\u00c3\u00a1", "\u00e1")
    .replaceAll("\u00c3\u00a9", "\u00e9")
    .replaceAll("\u00c3\u00ad", "\u00ed")
    .replaceAll("\u00c3\u00b3", "\u00f3")
    .replaceAll("\u00c3\u00ba", "\u00fa")
    .replaceAll("\u00c3\u0081", "\u00c1")
    .replaceAll("\u00c3\u0089", "\u00c9")
    .replaceAll("\u00c3\u008d", "\u00cd")
    .replaceAll("\u00c3\u0093", "\u00d3")
    .replaceAll("\u00c3\u009a", "\u00da")
    .replaceAll("\u00c3\u00b1", "\u00f1")
    .replaceAll("\u00c3\u0091", "\u00d1");
}

function cleanText(value) {
  return fixEncoding(value)
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function titleCase(value) {
  return fixEncoding(value)
    .toLowerCase()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function cleanAddress(value) {
  const address = fixEncoding(value).trim();
  if (!address || cleanText(address).includes("direccion por confirmar")) {
    return "Direccion por confirmar";
  }
  return address;
}

function hasPlaceholderAddress(value) {
  return cleanText(value).includes("direccion por confirmar") || cleanText(value).includes("direccion no disponible");
}

function genericStoreName(name) {
  const normalized = cleanText(name);
  return !normalized || ["drogueria", "droguerias", "farmacia", "farmacias", "drugstore", "node", "way", "relation"].includes(normalized);
}

function isOsmTechnicalLabel(value) {
  const normalized = cleanText(value);
  return (
    /(^|\s)(osm)\s+(node|way|relation)(\s|$)/.test(normalized) ||
    /(^|\s)(node|way|relation)\s+\d+(\s|$)/.test(normalized) ||
    /^(node|way|relation)$/.test(normalized)
  );
}

function storeAddressParts(store) {
  const address = cleanAddress(store?.direccion);
  if (cleanText(address).includes("direccion por confirmar")) return [];
  return address.split(",").map((part) => titleCase(part.trim())).filter(Boolean);
}

function cityFromStore(store) {
  const visibleParts = fixEncoding(store?.nombre_mostrar || "")
    .split(" - ")
    .map((part) => part.trim())
    .filter(Boolean);
  const knownCities = state.cities.map((city) => city.nombre);

  for (const part of visibleParts) {
    if (knownCities.some((city) => cleanText(city) === cleanText(part))) return part;
  }

  const parts = storeAddressParts(store);

  for (const part of parts) {
    if (knownCities.some((city) => cleanText(city) === cleanText(part))) return part;
  }

  const preferred = parts.find((part) =>
    ["bogota", "medellin", "cali", "marinilla", "envigado", "itagui", "sabaneta", "bello", "rionegro", "chapinero"].includes(cleanText(part)),
  );
  if (preferred) return preferred;

  return parts[2] || parts[1] || parts[0] || "";
}

function departmentFromCity(cityName) {
  const match = state.cities.find((city) => cleanText(city.nombre) === cleanText(cityName));
  return match?.departamento || "";
}

function departmentFromStore(store) {
  const city = cityFromStore(store);
  const departmentFromKnownCity = departmentFromCity(city);
  if (departmentFromKnownCity) return departmentFromKnownCity;

  const visibleParts = fixEncoding(store?.nombre_mostrar || "")
    .split(" - ")
    .map((part) => part.trim())
    .filter(Boolean);
  const addressParts = storeAddressParts(store);
  const knownDepartments = [...new Set(state.cities.map((city) => city.departamento).filter(Boolean))];

  for (const part of [...visibleParts, ...addressParts]) {
    if (knownDepartments.some((department) => cleanText(department) === cleanText(part))) return part;
  }

  if (addressParts.length >= 2) return addressParts[addressParts.length - 1];
  return "";
}

function looksLikeLocationText(value) {
  const normalized = cleanText(value)
    .replace(/^drogueria\s+/, "")
    .trim();
  return /^(calle|carrera|avenida|av|autopista|diagonal|transversal|tv|cra|cll|bulevar|boulevard|sector|barrio|centro|norte|sur|oriente|occidente)\b/.test(normalized);
}

function chainFromStore(store) {
  const name = cleanName(store?.nombre);
  const normalized = cleanText(name);
  const chains = [
    "cruz verde",
    "farmatodo",
    "la rebaja",
    "pasteur",
    "cafam",
    "colsubsidio",
    "copidrogas",
  ];

  const found = chains.find((chain) => normalized.includes(chain));
  if (found) return titleCase(found);
  if (!genericStoreName(name) && normalized !== "drogueria") return name;
  return "Drogueria";
}

function referenceFromAddress(store) {
  const parts = storeAddressParts(store);
  if (!parts.length) return "";
  const filtered = parts.filter((part) => cleanText(part) !== cleanText(cityFromStore(store)));
  return filtered[0] || parts[0] || "";
}

function genericReference(store) {
  const reference = referenceFromAddress(store);
  if (reference && !genericStoreName(reference) && !isOsmTechnicalLabel(reference)) return reference;

  const tokens = String(store?.place_id || "")
    .split(/[_-]+/)
    .map((token) => titleCase(token))
    .filter(Boolean)
    .filter((token) => !["Osm", "Drogueria", "Farmacia", "Farm"].includes(token))
    .filter((token) => !/^\d+$/.test(token));

  if (tokens.length >= 2) return `${tokens[tokens.length - 2]} ${tokens[tokens.length - 1]}`;
  if (tokens.length) return tokens[tokens.length - 1];
  return "Sede principal";
}

function storeReference(store) {
  const addressReference = referenceFromAddress(store);
  if (addressReference && !isOsmTechnicalLabel(addressReference)) return addressReference;

  const tokens = String(store?.place_id || "")
    .replace(/^osm_/i, "")
    .replace(/^drogueria_/i, "")
    .split(/[_-]+/)
    .filter(Boolean)
    .filter((token) => !["osm", "farm", "drogueria", "drugueria", "drugueri", "farmacia"].includes(cleanText(token)))
    .filter((token) => !/^\d+$/.test(token));

  if (tokens.length >= 2) return titleCase(tokens.slice(-2).join(" "));
  if (tokens.length) return titleCase(tokens[0]);
  return "Sede principal";
}

function locationFromStore(store) {
  const city = cityFromStore(store);
  const department = departmentFromStore(store);
  const addressParts = storeAddressParts(store);
  const filteredParts = addressParts.filter((part) => {
    const normalized = cleanText(part);
    return normalized !== cleanText(city) && normalized !== cleanText(department);
  });

  const bestAddressPart = filteredParts[0] || referenceFromAddress(store);
  if (bestAddressPart && !isOsmTechnicalLabel(bestAddressPart) && !genericStoreName(bestAddressPart)) return bestAddressPart;

  const reference = storeReference(store);
  if (reference && !isOsmTechnicalLabel(reference) && !genericStoreName(reference)) return reference;

  return "";
}

function strictLocationFromStore(store) {
  const city = cityFromStore(store);
  const department = departmentFromStore(store);
  const addressParts = storeAddressParts(store);
  const filteredParts = addressParts.filter((part) => {
    const normalized = cleanText(part);
    return normalized !== cleanText(city) && normalized !== cleanText(department);
  });

  const bestAddressPart = filteredParts[0];
  if (bestAddressPart && !isOsmTechnicalLabel(bestAddressPart) && !genericStoreName(bestAddressPart)) {
    return bestAddressPart;
  }

  return "";
}

function isMeaningfulStore(store) {
  const rawName = fixEncoding(store?.nombre || "");
  const visibleName = fixEncoding(store?.nombre_mostrar || "");
  const normalizedVisibleName = cleanText(visibleName);
  const address = cleanAddress(store?.direccion);
  const hasRealName = !genericStoreName(rawName);
  const hasRealVisibleName =
    visibleName &&
    !hasPlaceholderAddress(visibleName) &&
    !/^(bogota|medellin|marinilla|envigado|itagui|cali)\s+drogueria$/.test(normalizedVisibleName);
  const hasRealAddress = address !== "Direccion por confirmar";
  return hasRealName || hasRealVisibleName || hasRealAddress;
}

function cleanName(name, store = null) {
  const base = fixEncoding(name)
    .replace(/[_-]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  if (!base || genericStoreName(base) || isOsmTechnicalLabel(base) || cleanText(base).replace(/^drogueria\s+/, "").length < 3) {
    if (store) {
      const reference = storeReference(store);
      if (!genericStoreName(reference) && !isOsmTechnicalLabel(reference)) return titleCase(`Drogueria ${reference}`);
    }
    return "Drogueria";
  }

  if (cleanText(base).startsWith("drogueria ")) {
    const remainder = base.slice(10).trim();
    return remainder ? titleCase(`Drogueria ${remainder}`) : "Drogueria";
  }

  return titleCase(base);
}

function pharmacyNameFromStore(store) {
  const directName = cleanName(store?.nombre, null);
  if (directName && !genericStoreName(directName) && !isOsmTechnicalLabel(directName) && !looksLikeLocationText(directName)) {
    return directName;
  }

  const chain = chainFromStore(store);
  if (chain && !genericStoreName(chain) && !isOsmTechnicalLabel(chain) && !looksLikeLocationText(chain)) {
    return chain;
  }

  const visibleParts = fixEncoding(store?.nombre_mostrar || "")
    .split(" - ")
    .map((part) => part.trim())
    .filter(Boolean);
  const city = cityFromStore(store);
  const department = departmentFromStore(store);
  const candidate = visibleParts.find((part) =>
    !genericStoreName(part) &&
    !isOsmTechnicalLabel(part) &&
    !looksLikeLocationText(part) &&
    cleanText(part) !== cleanText(city) &&
    cleanText(part) !== cleanText(department)
  );
  return candidate || "";
}

function storeLabel(store) {
  if (
    store?.nombre_mostrar &&
    !hasPlaceholderAddress(store.nombre_mostrar) &&
    !isOsmTechnicalLabel(store.nombre_mostrar) &&
    !cleanText(store.nombre_mostrar).includes(" villavicencio ") &&
    !cleanText(store.nombre_mostrar).includes(" osm ")
  ) {
    return fixEncoding(store.nombre_mostrar);
  }
  const city = cityFromStore(store);
  const name = chainFromStore(store) || cleanName(store?.nombre, store);
  const reference = storeReference(store);
  const genericChain = genericStoreName(name);

  if (genericChain) {
    const fallbackReference = genericReference(store);
    const pieces = [city, fallbackReference]
      .filter(Boolean)
      .filter((piece, index, all) => all.findIndex((item) => cleanText(item) === cleanText(piece)) === index);
    return pieces.join(" - ");
  }

  const pieces = [city, name, reference]
    .filter(Boolean)
    .filter((piece, index, all) => all.findIndex((item) => cleanText(item) === cleanText(piece)) === index);
  return pieces.join(" - ");
}

function adminStoreLabel(store) {
  const city = cityFromStore(store);
  const department = departmentFromStore(store);
  const location = locationFromStore(store);
  const pharmacyName = pharmacyNameFromStore(store);
  const pieces = [
    city,
    department,
    location,
    pharmacyName,
  ]
    .filter(Boolean)
    .filter((piece, index, all) => all.findIndex((item) => cleanText(item) === cleanText(piece)) === index);
  return pieces.join(" - ") || "Drogueria por identificar";
}

function storeMatchesSelectedCity(store, selectedCity) {
  if (!selectedCity) return true;

  if (cleanText(cityFromStore(store)) === cleanText(selectedCity)) return true;

  const searchable = [
    store?.nombre,
    store?.nombre_mostrar,
    store?.direccion,
    store?.place_id,
    storeReference(store),
    locationFromStore(store),
  ]
    .map((value) => fixEncoding(value || ""))
    .join(" ");

  return cleanText(searchable).includes(cleanText(selectedCity));
}

function preferredStoresForCity(selectedCity) {
  const cityStores = state.adminStores.filter((store) => storeMatchesSelectedCity(store, selectedCity));
  if (!selectedCity) return cityStores;

  const curatedStores = cityStores.filter((store) => cleanText(store?.fuente || "") === "catalogo curado");
  return curatedStores.length ? curatedStores : cityStores;
}

function inventoryStoreLabel(store) {
  const selectedCity = el.adminStoreCitySelect.value.trim();
  const city = cityFromStore(store);
  const location = locationFromStore(store) || storeReference(store) || "Sede por confirmar";
  const pharmacyName = pharmacyNameFromStore(store) || cleanName(store?.nombre, store) || "Drogueria por identificar";

  if (selectedCity && cleanText(city) === cleanText(selectedCity)) {
    return [location || "Sede por confirmar", pharmacyName]
      .filter(Boolean)
      .filter((piece, index, all) => all.findIndex((item) => cleanText(item) === cleanText(piece)) === index)
      .join(" - ");
  }

  return adminStoreLabel(store);
}

function filteredAdminStores() {
  const selectedCity = el.adminStoreCitySelect.value.trim();
  const term = el.adminStoreFilter.value.trim();
  return preferredStoresForCity(selectedCity).filter((store) =>
    matchesFilter(`${adminStoreLabel(store)} ${store.direccion || ""} ${cityFromStore(store)}`, term),
  );
}

function storesForInventorySelect() {
  const selectedCity = el.adminStoreCitySelect.value.trim();
  if (!selectedCity) return [];
  return preferredStoresForCity(selectedCity);
}

function populateAdminStoreSelect(stores) {
  const currentValue = el.adminDrogueriaId.value;
  el.adminDrogueriaId.innerHTML = stores.length
    ? '<option value="">Selecciona una drogueria</option>'
    : (el.adminStoreCitySelect.value.trim()
        ? '<option value="">No hay droguerias cargadas o con nombre usable para esta ciudad</option>'
        : '<option value="">Primero selecciona una ciudad</option>');
  stores.forEach((store) => {
    const option = document.createElement("option");
    option.value = store.id;
    option.textContent = inventoryStoreLabel(store);
    el.adminDrogueriaId.appendChild(option);
  });
  if ([...el.adminDrogueriaId.options].some((option) => option.value === currentValue)) {
    el.adminDrogueriaId.value = currentValue;
  }
}

function concentrationLabel(value) {
  return fixEncoding(value || "").trim();
}

function joinMedicineTitle(nombreComercial, concentracion) {
  const commercial = fixEncoding(nombreComercial || "").trim();
  const concentration = concentrationLabel(concentracion);
  if (!commercial) return concentration || "Medicamento";
  if (!concentration) return commercial;

  const commercialKey = cleanText(commercial).replace(/\s+/g, "");
  const concentrationKey = cleanText(concentration).replace(/\s+/g, "");
  return commercialKey.includes(concentrationKey) ? commercial : `${commercial} ${concentration}`;
}

function medicineLabel(medicine) {
  return joinMedicineTitle(medicine?.nombre_comercial, medicine?.concentracion);
}

function medicineBrand(medicine) {
  const laboratorio = fixEncoding(medicine?.laboratorio || "").trim();
  if (laboratorio) return laboratorio;

  const commercial = fixEncoding(medicine?.nombre_comercial || medicine?.medicamento_nombre || "").trim();
  if (!commercial) return "MediTrack";

  const knownBrands = ["Dolex", "Advil", "Genfar", "MK", "La Rebaja", "Farmatodo"];
  const known = knownBrands.find((brand) => cleanText(commercial).includes(cleanText(brand)));
  if (known) return known;

  const firstWord = commercial.split(/\s+/)[0];
  return firstWord || "MediTrack";
}

function medicineTheme(medicine) {
  const key = cleanText(
    `${medicine?.nombre_generico || ""} ${medicine?.nombre_comercial || medicine?.medicamento_nombre || ""} ${medicine?.laboratorio || ""}`,
  );
  if (key.includes("acetaminofen") || key.includes("paracetamol") || key.includes("dolex")) {
    return { primary: "#ea580c", secondary: "#ffedd5", accent: "#9a3412" };
  }
  if (key.includes("ibuprofeno")) {
    return { primary: "#2563eb", secondary: "#dbeafe", accent: "#1d4ed8" };
  }
  if (key.includes("loratadina")) {
    return { primary: "#0f766e", secondary: "#ccfbf1", accent: "#115e59" };
  }
  if (key.includes("omeprazol")) {
    return { primary: "#7c3aed", secondary: "#ede9fe", accent: "#5b21b6" };
  }
  if (key.includes("naproxeno")) {
    return { primary: "#059669", secondary: "#d1fae5", accent: "#047857" };
  }
  return { primary: "#0f766e", secondary: "#dcfce7", accent: "#166534" };
}

function medicineArtTitle(medicine) {
  return joinMedicineTitle(medicine?.nombre_comercial || medicine?.medicamento_nombre, medicine?.concentracion);
}

function medicineArtSubtitle(medicine) {
  return fixEncoding(medicine?.nombre_generico || medicine?.principio_activo || "Medicamento").trim();
}

function shortMedicineText(value, max = 26) {
  const text = fixEncoding(value || "").trim();
  if (text.length <= max) return text;
  return `${text.slice(0, max - 1).trim()}…`;
}

function medicineImageSrc(medicine) {
  const title = shortMedicineText(medicineArtTitle(medicine), 26);
  const subtitle = shortMedicineText(medicineArtSubtitle(medicine), 24);
  const brand = shortMedicineText(medicineBrand(medicine), 12).toUpperCase();
  const concentration = shortMedicineText(concentrationLabel(medicine?.concentracion) || title.split(" ").slice(-2).join(" "), 12);
  const theme = medicineTheme(medicine);

  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="320" height="220" viewBox="0 0 320 220" role="img" aria-label="${escapeHtml(title)}">
      <defs>
        <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="${theme.primary}"/>
          <stop offset="100%" stop-color="${theme.accent}"/>
        </linearGradient>
      </defs>
      <rect width="320" height="220" rx="26" fill="#f8fafc"/>
      <rect x="24" y="24" width="272" height="172" rx="24" fill="url(#g)"/>
      <rect x="48" y="44" width="224" height="132" rx="18" fill="white" opacity="0.97"/>
      <rect x="64" y="58" width="62" height="18" rx="9" fill="${theme.secondary}"/>
      <text x="95" y="71" font-family="Arial, Helvetica, sans-serif" font-size="11" font-weight="700" fill="${theme.accent}" text-anchor="middle">${escapeHtml(brand)}</text>
      <text x="64" y="100" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="700" fill="#172033">${escapeHtml(title)}</text>
      <text x="64" y="124" font-family="Arial, Helvetica, sans-serif" font-size="14" fill="#4c5f78">${escapeHtml(subtitle)}</text>
      <rect x="64" y="140" width="86" height="24" rx="12" fill="${theme.secondary}"/>
      <text x="107" y="156" font-family="Arial, Helvetica, sans-serif" font-size="13" font-weight="700" fill="${theme.accent}" text-anchor="middle">${escapeHtml(concentration)}</text>
      <circle cx="246" cy="110" r="24" fill="${theme.secondary}"/>
      <circle cx="236" cy="110" r="10" fill="${theme.primary}" opacity="0.25"/>
      <circle cx="256" cy="110" r="10" fill="${theme.primary}" opacity="0.55"/>
      <text x="64" y="190" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="white" opacity="0.92">Presentacion referencial</text>
    </svg>
  `;

  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}

function matchesFilter(text, term) {
  if (!term) return true;
  return cleanText(text).includes(cleanText(term));
}

function resetInventoryForm() {
  state.editingInventoryId = null;
  el.inventoryAdminForm.reset();
  el.adminStoreCitySelect.value = "";
  el.inventoryFormTitle.textContent = "Actualizar inventario";
  el.inventorySelectionHelp.textContent = "Primero selecciona la ciudad, luego la drogueria y el medicamento.";
  el.inventoryAdminMessage.textContent = "";
  populateAdminStoreSelect(storesForInventorySelect());
}

function selectInventoryItem(item) {
  state.editingInventoryId = item.id;
  el.adminStoreCitySelect.value = cityFromStore(item.drogueria || "");
  populateAdminStoreSelect(storesForInventorySelect());
  el.adminDrogueriaId.value = String(item.drogueria?.id || "");
  el.adminMedicamentoId.value = String(item.medicamento?.id || "");
  el.adminCantidad.value = item.cantidad_stock ?? 0;
  el.adminPrecio.value = item.precio ?? "";
  el.adminLote.value = item.lote || "";
  el.inventoryFormTitle.textContent = `Editar inventario #${item.id}`;
  el.inventorySelectionHelp.textContent = `${medicineLabel(item.medicamento)} en ${storeLabel(item.drogueria)}.`;
  el.inventoryAdminMessage.textContent = "";
  renderAdminInventory();
}

function updateMap() {
  const c = center();
  el.mapFrame.src = `https://maps.google.com/maps?q=${c.latitud},${c.longitud}&z=14&output=embed`;
  el.userMarker.textContent = state.useExact ? "Ubicacion exacta" : currentAreaTitle();
  el.markers.innerHTML = "";
  el.userMarker.style.display = "none";
}

function resultCard(result) {
  const price = `<strong>${money(result.precio)}</strong>`;
  const stock = result.stock ? `<strong>${result.stock} und</strong>` : "";
  const medicine = fixEncoding(result.medicamento_nombre || "Medicamento buscado");
  const badgeClass = result.disponible ? "badge-ok" : "badge-warn";
  const badgeText = result.disponible ? "Disponible" : "Sin stock confirmado";
  const title = storeLabel(result);
  const address = cleanAddress(result.direccion);
  const displayMedicine = { nombre_comercial: medicine };

  return `
    <div class="medicine-visual">
      <img src="${medicineImageSrc(displayMedicine)}" alt="Presentacion de ${escapeHtml(medicine)}" loading="lazy" />
    </div>
    <div class="card-head">
      <h3 title="${escapeHtml(title)}">${escapeHtml(title)}</h3>
      <span class="${badgeClass}">${badgeText}</span>
    </div>
    <p class="address">${escapeHtml(address)}</p>
    <p class="medicine">${escapeHtml(medicine)}</p>
    <div class="metrics">${[price, stock].filter(Boolean).join("")}</div>
  `;
}

function availableMedicineCard(medicine) {
  const title = medicineLabel(medicine);
  const subtitle = fixEncoding(medicine.nombre_generico || "Medicamento disponible");
  const stores = `${medicine.total_droguerias || 0} droguerias`;
  const stock = `${medicine.stock_total || 0} und`;
  const price = medicine.precio_desde != null ? `Desde ${money(medicine.precio_desde)}` : "Precio por confirmar";

  return `
    <div class="medicine-visual">
      <img src="${medicineImageSrc(medicine)}" alt="Presentacion de ${escapeHtml(title)}" loading="lazy" />
    </div>
    <div class="card-head">
      <h3 title="${escapeHtml(title)}">${escapeHtml(title)}</h3>
      <span class="badge-ok">Disponible</span>
    </div>
    <p class="address">${escapeHtml(subtitle)}</p>
    <p class="medicine">${escapeHtml(stores)}</p>
    <div class="metrics"><strong>${price}</strong><strong>${stock}</strong></div>
  `;
}

function renderResults() {
  el.results.innerHTML = "";
  el.resultTitle.textContent = state.results.length ? "Hasta 3 droguerias recomendadas" : "Medicamentos disponibles";
  if (!state.results.length) {
    if (state.availableMedicines.length) {
      state.availableMedicines.forEach((medicine) => {
        const article = document.createElement("article");
        article.className = "result-card";
        article.innerHTML = availableMedicineCard(medicine);
        article.onclick = () => {
          el.input.value = fixEncoding(medicine.nombre_generico || medicine.nombre_comercial || "");
          el.form.requestSubmit();
        };
        el.results.appendChild(article);
      });
      updateMap();
      return;
    }

    el.results.innerHTML = `<div class="empty">${state.stores.length ? "No hay medicamentos disponibles cargados para esta ciudad todavia." : "Aun no hay droguerias para mostrar."}</div>`;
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
  el.topCityName.textContent = currentAreaTitle();
  updateMap();
}

async function loadStores() {
  const c = center();
  el.resultMessage.textContent = usingExactLocation()
    ? "Buscando medicamentos y droguerias cercanas..."
    : "Buscando droguerias cercanas...";
  state.stores = [];
  state.results = [];

  const availableMedicinesPromise = loadAvailableMedicines().then(() => {
    if (!state.results.length && state.availableMedicines.length) {
      el.resultMessage.textContent = usingExactLocation()
        ? "Mostrando medicamentos disponibles cerca de tu ubicacion exacta mientras terminamos de cargar las droguerias."
        : `Mostrando medicamentos disponibles en ${state.city.nombre} mientras terminamos de cargar las droguerias.`;
      renderResults();
    }
  });

  try {
    const params = new URLSearchParams({
      latitud: c.latitud,
      longitud: c.longitud,
      radio_km: state.city.radio_busqueda_km || 10,
      limite: 30,
      guardar: false,
    });
    const response = await fetch(`${API_URL}/api/v1/droguerias/cercanas?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudieron cargar droguerias cercanas");
    state.stores = data || [];
    await availableMedicinesPromise;
    el.resultMessage.textContent = state.stores.length
      ? usingExactLocation()
        ? `Se encontraron ${state.stores.length} droguerias cercanas a tu ubicacion exacta.`
        : `Se encontraron ${state.stores.length} droguerias cercanas en ${state.city.nombre}.`
      : "No se encontraron droguerias cercanas.";
  } catch (error) {
    await availableMedicinesPromise;
    state.stores = [];
    el.resultMessage.textContent = state.availableMedicines.length
      ? usingExactLocation()
        ? "Mostrando medicamentos disponibles cerca de tu ubicacion exacta."
        : `Mostrando medicamentos disponibles en ${state.city.nombre}.`
      : error.message;
  }
  renderResults();
}

async function loadAvailableMedicines() {
  const c = center();
  try {
    const params = new URLSearchParams({
      radio_km: state.city.radio_busqueda_km || 10,
      limite: 24,
    });
    if (state.useExact && state.exact) {
      params.set("latitud", c.latitud);
      params.set("longitud", c.longitud);
    } else {
      params.set("ciudad", state.city.slug);
    }

    const response = await fetch(`${API_URL}/api/v1/inventario/disponibles?${params}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudieron cargar medicamentos disponibles");
    state.availableMedicines = asList(data.resultados || data);
  } catch {
    state.availableMedicines = [];
  }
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
      state.exact = { latitud: position.coords.latitude, longitud: position.coords.longitude };
      const closestCity = nearestKnownCity(state.exact);
      if (closestCity) {
        state.city = closestCity;
        syncCitySelectors();
      }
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
        ["contrase\u00f1a"]: el.loginPassword.value,
        ["contrase\u00c3\u00b1a"]: el.loginPassword.value,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(apiMessage(data, "No se pudo iniciar sesion"));

    const role = normalizeRole(data.usuario?.rol) || roleFromToken(data.access_token);
    if (role === "admin") {
      state.adminToken = data.access_token;
      showStep("admin");
      setTimeout(() => loadAdminDashboard(), 100);
      return;
    }

    openWelcomeSelection();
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
        ["contrase\u00f1a"]: el.registerPassword.value,
        ["contrase\u00c3\u00b1a"]: el.registerPassword.value,
        rol: "paciente",
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(apiMessage(data, "No se pudo crear la cuenta"));
    showStep("login");
  } catch (error) {
    el.registerMessage.textContent = error.message;
  }
}

async function loadAdminDashboard() {
  resetInventoryForm();
  el.adminMedicineList.innerHTML = "<article><p>Cargando medicamentos...</p></article>";
  el.adminStoreList.innerHTML = "<article><p>Cargando droguerias...</p></article>";
  el.adminInventoryList.innerHTML = "<article><p>Cargando inventario...</p></article>";
  el.adminAlerts.innerHTML = "<article><p>Cargando alertas...</p></article>";
  await Promise.all([loadAdminAnalytics(), loadAdminMedicines(), loadAdminStores(), loadAdminInventory()]);
}

async function loadAdminAnalytics() {
  try {
    const response = await fetch(`${API_URL}/api/v1/analitica/inventario`, {
      headers: { Authorization: `Bearer ${state.adminToken}` },
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudo cargar analitica");
    el.metricItems.textContent = data.total_items ?? 0;
    el.metricAvailable.textContent = data.items_disponibles ?? 0;
    el.metricValue.textContent = money(data.valor_estimado_inventario || 0);
    renderAdminAlerts(data.alertas_stock_bajo || []);
  } catch (error) {
    el.adminAlerts.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

async function loadAdminMedicines() {
  try {
    const response = await fetch(`${API_URL}/api/v1/medicamentos/?limite=12`);
    const raw = await response.json();
    if (!response.ok) throw new Error("No se pudieron cargar medicamentos");
    state.adminMedicines = asList(raw);
    el.adminMedicineTitle.textContent = `Medicamentos (${state.adminMedicines.length})`;
    el.adminMedicamentoId.innerHTML = '<option value="">Selecciona un medicamento</option>';
    state.adminMedicines.forEach((medicine) => {
      const option = document.createElement("option");
      option.value = medicine.id;
      option.textContent = `${fixEncoding(medicine.nombre_comercial)} - ${fixEncoding(medicine.nombre_generico || "Sin generico")}`;
      el.adminMedicamentoId.appendChild(option);
    });
    renderAdminMedicines();
  } catch (error) {
    state.adminMedicines = [];
    el.adminMedicineList.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

async function loadAdminStores() {
  try {
    const response = await fetch(`${API_URL}/api/v1/droguerias/?limite=200`);
    const raw = await response.json();
    if (!response.ok) throw new Error("No se pudieron cargar droguerias");
    state.adminStores = asList(raw);
    const meaningfulCount = state.adminStores.filter(isMeaningfulStore).length;
    el.adminStoreTitle.textContent = `Droguerias disponibles (${meaningfulCount} identificables de ${state.adminStores.length} registradas)`;
    populateAdminStoreSelect(storesForInventorySelect());
    renderAdminStores();
  } catch (error) {
    state.adminStores = [];
    el.adminStoreList.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

async function loadAdminInventory() {
  try {
    const response = await fetch(`${API_URL}/api/v1/inventario/resumen?limite=20`, {
      headers: { Authorization: `Bearer ${state.adminToken}` },
    });
    const items = await response.json();
    if (!response.ok) throw new Error(items.detail || "No se pudo cargar inventario");
    state.adminInventoryItems = asList(items);
    renderAdminInventory();
  } catch (error) {
    state.adminInventoryItems = [];
    el.adminInventoryList.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

function renderAdminMedicines() {
  const term = el.adminMedicineFilter.value.trim();
  const medicines = state.adminMedicines.filter((medicine) =>
    matchesFilter(
      `${medicine.nombre_comercial} ${medicine.nombre_generico || ""} ${medicine.concentracion || ""}`,
      term,
    ),
  );

  el.adminMedicineList.innerHTML = medicines.length
    ? medicines.map((medicine) => `
        <article data-medicine-id="${medicine.id}">
          <h3>${fixEncoding(medicine.nombre_comercial)}</h3>
          <p>${fixEncoding(medicine.nombre_generico || "Sin generico")} ${medicine.concentracion ? `- ${fixEncoding(medicine.concentracion)}` : ""}</p>
          <div class="admin-list-actions">
            <button class="secondary js-use-medicine" type="button" data-medicine-id="${medicine.id}">Usar en inventario</button>
          </div>
        </article>
      `).join("")
    : "<article><p>No hay medicamentos para mostrar.</p></article>";
}

function renderAdminStores() {
  const stores = filteredAdminStores();
  populateAdminStoreSelect(storesForInventorySelect());

  el.adminStoreList.innerHTML = stores.length
    ? stores.map((store) => `
          <article data-store-id="${store.id}">
            <h3>${adminStoreLabel(store)}${isMeaningfulStore(store) ? "" : " (pendiente de identificar)"}</h3>
            <p>${cleanAddress(store.direccion) !== "Direccion por confirmar" ? cleanAddress(store.direccion) : storeReference(store)}</p>
            <div class="admin-list-actions">
              <button class="secondary js-use-store" type="button" data-store-id="${store.id}">Usar en inventario</button>
              <button class="secondary js-rename-store" type="button" data-store-id="${store.id}">Editar nombre visible</button>
            </div>
          </article>
        `).join("")
    : "<article><p>No hay droguerias para mostrar.</p></article>";
}

function renderAdminInventory() {
  const term = el.adminInventoryFilter.value.trim();
  const items = state.adminInventoryItems.filter((item) =>
    matchesFilter(
      `${medicineLabel(item.medicamento)} ${storeLabel(item.drogueria)} ${item.lote || ""}`,
      term,
    ),
  );

  el.adminInventoryList.innerHTML = items.length
    ? items.map((item) => {
        const store = item.drogueria || {};
        const medicine = item.medicamento || {};
        const stockClass = item.esta_disponible ? "ok" : "warn";
        const stockLabel = item.esta_disponible ? "Disponible" : "Sin stock";
        const selectedClass = state.editingInventoryId === item.id ? "is-selected" : "";
        return `
          <article class="${selectedClass}" data-inventory-id="${item.id}">
            <div class="inventory-top">
              <div>
                <h3>${medicineLabel(medicine) || "Medicamento sin nombre"}</h3>
                <p>${storeLabel(store)}</p>
              </div>
              <span class="inventory-pill ${stockClass}">${stockLabel}</span>
            </div>
            <div class="inventory-meta">
              <span>${money(item.precio)}</span>
              <span>${item.cantidad_stock} unidades</span>
              <span>${item.lote ? `Lote ${fixEncoding(item.lote)}` : "Sin lote"}</span>
            </div>
            <div class="admin-list-actions">
              <button class="secondary js-edit-inventory" type="button" data-inventory-id="${item.id}">Editar</button>
            </div>
          </article>
        `;
      }).join("")
    : "<article><p>No hay inventario para mostrar.</p></article>";
}

function renderAdminAlerts(alerts) {
  el.adminAlerts.innerHTML = alerts.length
    ? alerts.map((alert) => `
        <article>
          <h3>${fixEncoding(alert.medicamento || `Medicamento ${alert.medicamento_id}`)}</h3>
          <p>Drogueria ${alert.drogueria_id}: stock ${alert.stock} / minimo ${alert.stock_minimo}</p>
        </article>
      `).join("")
    : "<article><p>No hay alertas de stock bajo.</p></article>";
}

async function createMedicine(event) {
  event.preventDefault();
  el.medicineAdminMessage.textContent = "Guardando medicamento...";
  const payload = {
    nombre_comercial: el.adminNombreComercial.value.trim(),
    nombre_generico: el.adminNombreGenerico.value.trim(),
    principio_activo: el.adminPrincipioActivo.value.trim() || null,
    concentracion: el.adminConcentracion.value.trim() || null,
    forma_farmaceutica: el.adminForma.value.trim() || null,
    laboratorio: el.adminLaboratorio.value.trim() || null,
  };

  try {
    const response = await fetch(`${API_URL}/api/v1/medicamentos/`, {
      method: "POST",
      headers: adminHeaders(),
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudo guardar el medicamento");
    el.medicineAdminMessage.textContent = `Medicamento creado con ID ${data.id}`;
    el.medicineAdminForm.reset();
    loadAdminMedicines();
  } catch (error) {
    el.medicineAdminMessage.textContent = error.message;
  }
}

async function syncInventory(event) {
  event.preventDefault();
  const isEditing = Boolean(state.editingInventoryId);
  el.inventoryAdminMessage.textContent = isEditing ? "Actualizando inventario..." : "Sincronizando inventario...";
  const payload = {
    drogueria_id: Number(el.adminDrogueriaId.value),
    medicamento_id: Number(el.adminMedicamentoId.value),
    cantidad: Number(el.adminCantidad.value),
    precio: el.adminPrecio.value ? Number(el.adminPrecio.value) : null,
    lote: el.adminLote.value.trim() || null,
  };

  try {
    const response = await fetch(
      isEditing
        ? `${API_URL}/api/v1/inventario/${state.editingInventoryId}`
        : `${API_URL}/api/v1/inventario/sincronizar`,
      {
      method: isEditing ? "PUT" : "POST",
      headers: adminHeaders(),
      body: JSON.stringify(
        isEditing
          ? {
              cantidad_stock: payload.cantidad,
              precio: payload.precio,
              lote: payload.lote,
            }
          : payload,
      ),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudo sincronizar inventario");
    el.inventoryAdminMessage.textContent = isEditing ? "Inventario actualizado correctamente." : "Inventario sincronizado correctamente.";
    resetInventoryForm();
    await Promise.all([loadAdminAnalytics(), loadAdminInventory(), loadAdminStores()]);
  } catch (error) {
    el.inventoryAdminMessage.textContent = error.message;
  }
}

async function dedupeStores() {
  el.adminStoreSyncMessage.textContent = "";
  el.adminStoreList.innerHTML = "<article><p>Depurando duplicados...</p></article>";
  try {
    const response = await fetch(`${API_URL}/api/v1/droguerias/depurar-duplicados`, {
      method: "POST",
      headers: adminHeaders(),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudieron depurar las droguerias");
    el.inventoryAdminMessage.textContent = `${data.droguerias_eliminadas} droguerias duplicadas eliminadas.`;
    await Promise.all([loadAdminStores(), loadAdminInventory(), loadStores()]);
  } catch (error) {
    el.adminStoreList.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

async function rebuildStoreNames() {
  el.adminStoreSyncMessage.textContent = "";
  el.adminStoreList.innerHTML = "<article><p>Corrigiendo nombres visibles segun direccion...</p></article>";
  try {
    const response = await fetch(`${API_URL}/api/v1/droguerias/recalcular-nombres`, {
      method: "POST",
      headers: adminHeaders(),
      body: JSON.stringify({ forzar: true }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(apiMessage(data, "No se pudieron recalcular los nombres"));
    el.inventoryAdminMessage.textContent = `${data.nombres_actualizados} droguerias actualizadas segun la direccion.`;
    await Promise.all([loadAdminStores(), loadAdminInventory(), loadStores()]);
  } catch (error) {
    el.adminStoreList.innerHTML = `<article><p>${error.message}</p></article>`;
  }
}

function syncProviderLabel() {
  return state.mapProvider === "google" ? "Google Maps" : "OpenStreetMap";
}

async function syncStoresFromProvider() {
  const citySlug = el.adminSyncCitySelect.value;
  const selectedCity = state.cities.find((city) => city.slug === citySlug);
  el.adminStoreSyncMessage.textContent = `Sincronizando ${selectedCity?.nombre || citySlug} con ${syncProviderLabel()}...`;

  try {
    const response = await fetch(`${API_URL}/api/v1/droguerias/sincronizar-ciudad`, {
      method: "POST",
      headers: adminHeaders(),
      body: JSON.stringify({
        ciudad: citySlug,
        proveedor: state.mapProvider,
        limite: 20,
        radio_km: selectedCity?.radio_busqueda_km || 10,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(apiMessage(data, "No se pudieron sincronizar las droguerias"));

    state.adminSyncedCity = selectedCity?.nombre || "";
    el.adminStoreCitySelect.value = state.adminSyncedCity;
    el.adminStoreFilter.value = state.adminSyncedCity;
    el.adminStoreSyncMessage.textContent = `${data.ciudad}: ${data.nuevas} nuevas, ${data.existentes} ya registradas.`;
    await Promise.all([loadAdminStores(), loadStores()]);
  } catch (error) {
    el.adminStoreSyncMessage.textContent = error.message;
  }
}

async function renameStore(storeId) {
  const store = state.adminStores.find((item) => String(item.id) === String(storeId));
  if (!store) return;

  const suggested = store.nombre_mostrar || storeLabel(store);
  const nextName = window.prompt("Nombre visible para esta drogueria:", suggested);
  if (nextName == null) return;

  const cleanValue = nextName.trim();
  if (!cleanValue) {
    el.inventoryAdminMessage.textContent = "El nombre visible no puede quedar vacio.";
    return;
  }

  el.inventoryAdminMessage.textContent = "Guardando nombre visible...";
  try {
    const response = await fetch(`${API_URL}/api/v1/droguerias/${store.id}`, {
      method: "PUT",
      headers: adminHeaders(),
      body: JSON.stringify({
        nombre: store.nombre,
        nombre_mostrar: cleanValue,
        direccion: store.direccion,
        telefono: store.telefono,
        latitud: store.latitud ? Number(store.latitud) : null,
        longitud: store.longitud ? Number(store.longitud) : null,
        fuente: store.fuente,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(apiMessage(data, "No se pudo guardar el nombre visible"));
    el.inventoryAdminMessage.textContent = "Nombre visible actualizado.";
    await Promise.all([loadAdminStores(), loadAdminInventory(), loadStores()]);
  } catch (error) {
    el.inventoryAdminMessage.textContent = error.message;
  }
}

function renderCities() {
  el.city.innerHTML = "";
  el.startCity.innerHTML = "";
  el.adminSyncCitySelect.innerHTML = "";
  el.adminStoreCitySelect.innerHTML = '<option value="">Selecciona una ciudad</option>';

  state.cities.forEach((city) => {
    const option = document.createElement("option");
    option.value = city.slug;
    option.textContent = `${city.nombre} - ${city.departamento}`;
    el.city.appendChild(option);
    el.startCity.appendChild(option.cloneNode(true));
    el.adminSyncCitySelect.appendChild(option.cloneNode(true));
    const inventoryCityOption = document.createElement("option");
    inventoryCityOption.value = city.nombre;
    inventoryCityOption.textContent = `${city.nombre} - ${city.departamento}`;
    el.adminStoreCitySelect.appendChild(inventoryCityOption);
  });

  el.city.value = state.city.slug;
  el.startCity.value = state.city.slug;
  el.adminSyncCitySelect.value = state.city.slug;
  el.adminStoreCitySelect.value = "";
  el.topCityName.textContent = currentAreaTitle();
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
  el.resultMessage.textContent = usingExactLocation()
    ? `Buscando "${query}" cerca de tu ubicacion exacta...`
    : `Buscando "${query}" en ${state.city.nombre}...`;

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
    el.resultTitle.textContent = "Hasta 3 droguerias recomendadas";
    el.resultMessage.textContent = `${currentAreaTitle()}: ${data.mensaje || "Busqueda completada."}`;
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
      state.mapProvider = data.mapas?.proveedor || "openstreetmap";
    }
  } catch {}

  renderCities();
  el.syncStoresButton.textContent = state.mapProvider === "google" ? "Sincronizar con Google" : "Sincronizar ciudad";
  renderResults();
  showStep("access");
}

el.showLogin.onclick = () => {
  clearLoginForm();
  showStep("login");
};

el.showRegister.onclick = () => {
  clearRegisterForm();
  showStep("register");
};

el.guest.onclick = () => openWelcomeSelection();
el.backLogin.onclick = () => showStep("access");
el.backRegister.onclick = () => showStep("access");
el.backWelcome.onclick = () => showStep("access");
el.adminLogout.onclick = () => {
  state.adminToken = "";
  showStep("access");
};

el.loginForm.onsubmit = login;
el.registerForm.onsubmit = register;
el.medicineAdminForm.onsubmit = createMedicine;
el.inventoryAdminForm.onsubmit = syncInventory;
el.refreshAdmin.onclick = loadAdminDashboard;
el.resetInventoryFormButton.onclick = resetInventoryForm;
el.dedupeStoresButton.onclick = dedupeStores;
el.rebuildStoreNamesButton.onclick = rebuildStoreNames;
el.syncStoresButton.onclick = syncStoresFromProvider;
el.adminMedicineFilter.oninput = renderAdminMedicines;
el.adminStoreFilter.oninput = renderAdminStores;
el.adminStoreCitySelect.onchange = renderAdminStores;
el.adminInventoryFilter.oninput = renderAdminInventory;

el.startCity.onchange = () => {
  state.city = state.cities.find((city) => city.slug === el.startCity.value);
  syncCitySelectors();
  if (!usingExactLocation()) {
    el.topCityName.textContent = currentAreaTitle();
  }
};

el.city.onchange = () => {
  state.city = state.cities.find((city) => city.slug === el.city.value);
  el.startCity.value = state.city.slug;
  setMode(false);
  loadStores();
};

el.continueBtn.onclick = () => {
  state.exact = null;
  el.startLocationMessage.textContent = `Buscando medicamentos en ${state.city.nombre}.`;
  openApp(false);
};

el.allowExact.onclick = () => askExact(true);
el.cityMode.onclick = () => el.city.focus();
el.exactMode.onclick = () => askExact(false);
el.form.onsubmit = search;

el.adminMedicineList.onclick = (event) => {
  const button = event.target.closest(".js-use-medicine");
  if (!button) return;
  el.adminMedicamentoId.value = button.dataset.medicineId;
  el.inventorySelectionHelp.textContent = "Medicamento seleccionado para el formulario de inventario.";
};

el.adminStoreList.onclick = (event) => {
  const useButton = event.target.closest(".js-use-store");
  if (useButton) {
    el.adminDrogueriaId.value = useButton.dataset.storeId;
    el.inventorySelectionHelp.textContent = "Drogueria seleccionada para el formulario de inventario.";
    return;
  }

  const renameButton = event.target.closest(".js-rename-store");
  if (renameButton) {
    renameStore(renameButton.dataset.storeId);
  }
};

el.adminInventoryList.onclick = (event) => {
  const button = event.target.closest(".js-edit-inventory");
  if (!button) return;
  const item = state.adminInventoryItems.find((inventoryItem) => String(inventoryItem.id) === button.dataset.inventoryId);
  if (item) selectInventoryItem(item);
};

init();
