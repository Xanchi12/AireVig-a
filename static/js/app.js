/* AireVigía · interacciones generales */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const menuBtn = document.getElementById("menuBtn");

    function cerrarMenu() {
      if (!sidebar) return;
      sidebar.classList.remove("abierto");
      if (overlay) overlay.hidden = true;
    }

    if (menuBtn && sidebar) {
      menuBtn.addEventListener("click", function () {
        sidebar.classList.toggle("abierto");
        if (overlay) overlay.hidden = !sidebar.classList.contains("abierto");
      });
    }
    if (overlay) overlay.addEventListener("click", cerrarMenu);
    window.addEventListener("resize", function () {
      if (window.innerWidth > 1100) cerrarMenu();
    });

    document.querySelectorAll(".message-close").forEach(function (boton) {
      boton.addEventListener("click", function () {
        const mensaje = boton.closest(".message");
        if (mensaje) mensaje.remove();
      });
    });

    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (evento) {
        if (!window.confirm(form.dataset.confirm)) evento.preventDefault();
      });
    });

    document.querySelectorAll("input[type=file][data-nombre]").forEach(function (input) {
      input.addEventListener("change", function () {
        const destino = document.getElementById(input.dataset.nombre);
        if (destino) {
          destino.textContent = input.files.length ? input.files[0].name : "Ningún archivo seleccionado";
        }
      });
    });

    document.querySelectorAll("[data-now]").forEach(function (input) {
      if (!input.value) {
        const ahora = new Date();
        ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset());
        input.value = ahora.toISOString().slice(0, 16);
      }
    });

    document.querySelectorAll("select[data-auto-submit]").forEach(function (select) {
      select.addEventListener("change", function () {
        if (select.form) select.form.submit();
      });
    });

    if (window.Chart) {
      Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
      Chart.defaults.font.size = 11;
      Chart.defaults.color = "#68817d";
      Chart.defaults.plugins.legend.labels.usePointStyle = true;
      Chart.defaults.plugins.legend.labels.boxWidth = 7;
      Chart.defaults.plugins.legend.labels.padding = 14;
      Chart.defaults.elements.line.tension = 0.35;
      Chart.defaults.elements.line.borderWidth = 2.2;
      Chart.defaults.elements.point.radius = 2.5;
      Chart.defaults.elements.point.hoverRadius = 4;
    }
  });

  const Aire = {
    format(valor, decimales) {
      if (valor === null || valor === undefined || Number.isNaN(Number(valor))) return "—";
      const dec = decimales === undefined ? 1 : decimales;
      return Number(valor).toLocaleString("es-CO", {
        minimumFractionDigits: dec,
        maximumFractionDigits: dec,
      });
    },

    nivel(valor, umbral) {
      if (valor === null || valor === undefined || !umbral) {
        return { clave: "sin-dato", etiqueta: "Sin dato", color: "#94a3b8" };
      }
      if (valor <= umbral.bajo) return { clave: "bajo", etiqueta: "Bajo", color: "#16a34a" };
      if (valor <= umbral.medio) return { clave: "moderado", etiqueta: "Moderado", color: "#eab308" };
      if (valor <= umbral.alto) return { clave: "alto", etiqueta: "Alto", color: "#f97316" };
      return { clave: "critico", etiqueta: "Crítico", color: "#dc2626" };
    },

    colorPara(valor, umbral) {
      return this.nivel(valor, umbral).color;
    },

    mapa(id, opciones) {
      const opcionesMapa = Object.assign(
        { centro: [4.6486, -74.09], zoom: 12, zoomControl: true, scrollWheelZoom: true },
        opciones || {}
      );
      const mapa = L.map(id, {
        zoomControl: opcionesMapa.zoomControl,
        scrollWheelZoom: opcionesMapa.scrollWheelZoom,
        attributionControl: true,
      }).setView(opcionesMapa.centro, opcionesMapa.zoom);

      const capaOSM = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19,
        referrerPolicy: "strict-origin-when-cross-origin",
      });
      const capaRespaldo = L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        {
          attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
          maxZoom: 19,
          referrerPolicy: "strict-origin-when-cross-origin",
        }
      );
      let mosaicosCargados = 0;
      let mosaicosFallidos = 0;
      let usandoRespaldo = false;

      capaOSM.on("tileload", function () {
        mosaicosCargados += 1;
      });
      capaOSM.on("tileerror", function () {
        mosaicosFallidos += 1;
      });

      // Si OpenStreetMap bloquea la red (403) o no responde, cambia a Esri.
      setTimeout(function () {
        if (usandoRespaldo || mosaicosCargados > 0 || mosaicosFallidos < 4) return;
        usandoRespaldo = true;
        mapa.removeLayer(capaOSM);
        capaRespaldo.addTo(mapa);
        const aviso = L.control({ position: "topright" });
        aviso.onAdd = function () {
          const div = L.DomUtil.create("div", "map-tile-notice");
          div.textContent = "Mapa base alternativo";
          return div;
        };
        aviso.addTo(mapa);
      }, 6000);

      capaOSM.addTo(mapa);

      L.control.scale({ imperial: false, position: "bottomright" }).addTo(mapa);
      return mapa;
    },

    marcadorEstacion(fila, meta, umbral) {
      const nivel = fila.nivel || this.nivel(fila.valor, umbral);
      const valor = fila.valor === null || fila.valor === undefined ? "—" : this.format(fila.valor, meta.decimales);
      const html = `
        <div class="station-marker" style="--nivel:${nivel.color}">
          <span class="pin-dot">${fila.codigo ? fila.codigo.replace("EST-", "") : "•"}</span>
          <span>${valor}</span>
        </div>`;
      const icono = L.divIcon({ html, className: "", iconSize: [0, 26], iconAnchor: [18, 13], popupAnchor: [0, -12] });
      return L.marker([fila.lat, fila.lng], { icon: icono, riseOnHover: true });
    },

    marcadorCompacto(fila, meta, umbral) {
      const nivel = fila.nivel || this.nivel(fila.valor, umbral);
      return L.circleMarker([fila.lat, fila.lng], {
        radius: 7,
        color: "#ffffff",
        weight: 2,
        fillColor: nivel.color,
        fillOpacity: 1,
      });
    },

    popupEstacion(fila, meta, umbral) {
      const nivel = fila.nivel || this.nivel(fila.valor, umbral);
      const valor = fila.valor === null || fila.valor === undefined ? "—" : this.format(fila.valor, meta.decimales);
      const fecha = fila.fecha ? new Date(fila.fecha).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short" }) : "Sin datos";
      return `
        <div class="popup-title">${fila.nombre}</div>
        <div class="popup-sub">${fila.codigo} · ${fila.zona || "Sin zona"}</div>
        <div class="popup-value" style="color:${nivel.color}">${valor} <small>${meta.unidad}</small></div>
        <div style="margin-top:4px"><span class="badge badge-nivel" style="background:${nivel.color}1f;color:${nivel.color};border-color:${nivel.color}55">${nivel.etiqueta}</span></div>
        <div class="popup-grid">
          <span>Elevación</span><strong>${fila.elevacion ? this.format(fila.elevacion, 0) + " m" : "—"}</strong>
          <span>Último dato</span><strong>${fecha}</strong>
        </div>
        <a class="popup-link" href="/estaciones/${fila.id}/">Ver estación →</a>`;
    },
  };

  window.Aire = Aire;
})();
