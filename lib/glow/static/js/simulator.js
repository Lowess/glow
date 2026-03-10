(function () {
  const bootstrap = window.GLOW_SIMULATOR_BOOTSTRAP || {
    boxes: [],
    strips: [],
    pixels: [],
    brightness: 255,
    frame_id: 0,
  };

  const POLL_INTERVAL_MS = 80;

  let activeStripName = null;
  let pinnedStripName = null;
  let refreshInFlight = false;
  let currentState = bootstrap;

  const controlsRoot = document.getElementById("simulator-controls");
  const bookshelfRoot = document.getElementById("simulator-bookshelf-grid");
  const stripTrackRoot = document.getElementById("simulator-strip-track");
  const stripLegendRoot = document.getElementById("simulator-strip-legend");
  const frameIdRoot = document.getElementById("sim-frame-id");
  const frameMetaRoot = document.getElementById("sim-frame-meta");

  const dom = {
    bookshelfLeds: [],
    trackLeds: [],
    controlsBuilt: false,
    sceneBuilt: false,
  };

  function setText(node, value) {
    if (node) {
      node.textContent = value;
    }
  }

  function scaledColor(rgb, brightness) {
    const factor = Math.max(0, Math.min(255, brightness || 255)) / 255;
    const r = Math.round((rgb[0] || 0) * factor);
    const g = Math.round((rgb[1] || 0) * factor);
    const b = Math.round((rgb[2] || 0) * factor);
    return `rgb(${r}, ${g}, ${b})`;
  }

  function ledPositions(edge, count, reverse) {
    const positions = [];
    for (let index = 0; index < count; index += 1) {
      const ratio = count <= 1 ? 0.5 : index / (count - 1);
      const value = reverse ? 1 - ratio : ratio;

      if (edge === "left") {
        positions.push({ x: 0, y: value });
      } else if (edge === "right") {
        positions.push({ x: 1, y: value });
      } else if (edge === "top") {
        positions.push({ x: value, y: 0 });
      } else {
        positions.push({ x: value, y: 1 });
      }
    }
    return positions;
  }

  function edgePoint(edge, ratio) {
    if (edge === "right") {
      return { x: 1, y: 1 - ratio };
    }
    if (edge === "top") {
      return { x: 1 - ratio, y: 0 };
    }
    if (edge === "left") {
      return { x: 0, y: ratio };
    }
    return { x: ratio, y: 1 };
  }

  function distributeCounts(total, weights) {
    if (total <= 0) {
      return weights.map(() => 0);
    }

    const sum = weights.reduce((acc, weight) => acc + weight, 0);
    const raw = weights.map((weight) => (weight / sum) * total);
    const counts = raw.map((value) => Math.floor(value));
    let assigned = counts.reduce((acc, value) => acc + value, 0);

    if (total >= weights.length) {
      counts.forEach((value, index) => {
        if (value === 0) {
          counts[index] = 1;
          assigned += 1;
        }
      });
    }

    while (assigned > total) {
      const largest = counts.reduce(
        (best, value, index) => (value > counts[best] ? index : best),
        0
      );
      counts[largest] -= 1;
      assigned -= 1;
    }

    const remainders = raw
      .map((value, index) => ({ index: index, remainder: value - Math.floor(value) }))
      .sort((left, right) => right.remainder - left.remainder);

    let remainderIndex = 0;
    while (assigned < total) {
      const next = remainders[remainderIndex % remainders.length];
      counts[next.index] += 1;
      assigned += 1;
      remainderIndex += 1;
    }

    return counts;
  }

  function perimeterLedPositions(box, startEdge, count, reverse) {
    const clockwise = ["bottom", "right", "top", "left"];
    const anchor = clockwise.includes(startEdge) ? startEdge : "bottom";
    const anchorIndex = clockwise.indexOf(anchor);
    const order = clockwise.slice(anchorIndex).concat(clockwise.slice(0, anchorIndex));

    if (reverse) {
      order.reverse();
    }

    const lengths = order.map((edge) => (edge === "top" || edge === "bottom" ? box.width : box.height));
    const counts = distributeCounts(count, lengths);
    const positions = [];

    order.forEach((edge, orderIndex) => {
      const edgeCount = counts[orderIndex];
      for (let index = 0; index < edgeCount; index += 1) {
        const ratio = (index + 0.5) / edgeCount;
        const point = edgePoint(edge, reverse ? 1 - ratio : ratio);
        positions.push(point);
      }
    });

    return positions.slice(0, count);
  }

  function uShapeLedPositions(box, count, reverse) {
    const order = reverse ? ["right", "top", "left"] : ["left", "top", "right"];
    const lengths = order.map((edge) => (edge === "top" ? box.width : box.height));
    const counts = distributeCounts(count, lengths);
    const positions = [];

    order.forEach((edge, orderIndex) => {
      const edgeCount = counts[orderIndex];
      for (let index = 0; index < edgeCount; index += 1) {
        const ratio = (index + 0.5) / edgeCount;

        if (edge === "left") {
          positions.push({ x: 0, y: reverse ? ratio : 1 - ratio });
        } else if (edge === "right") {
          positions.push({ x: 1, y: reverse ? 1 - ratio : ratio });
        } else {
          positions.push({ x: reverse ? 1 - ratio : ratio, y: 0 });
        }
      }
    });

    return positions.slice(0, count);
  }

  function stripByIndex(strips, index) {
    for (let i = 0; i < strips.length; i += 1) {
      const strip = strips[i];
      if (index >= strip.start && index < strip.stop) {
        return strip;
      }
    }
    return null;
  }

  function setHighlight(stripName) {
    activeStripName = stripName;
    const current = pinnedStripName || activeStripName;
    document.querySelectorAll("[data-strip-name]").forEach((node) => {
      node.classList.toggle("is-highlighted", Boolean(current) && node.dataset.stripName === current);
    });
    document.querySelectorAll(".simulator-control-card").forEach((node) => {
      node.classList.toggle("is-highlighted", Boolean(current) && node.dataset.stripName === current);
    });
  }

  function bindHover(node, stripName) {
    node.dataset.stripName = stripName;
    node.addEventListener("mouseenter", () => {
      if (!pinnedStripName) {
        setHighlight(stripName);
      }
    });
    node.addEventListener("mouseleave", () => {
      if (!pinnedStripName) {
        setHighlight(null);
      }
    });
    node.addEventListener("click", () => {
      pinnedStripName = pinnedStripName === stripName ? null : stripName;
      setHighlight(stripName);
      if (!pinnedStripName) {
        setHighlight(null);
      }
    });
  }

  function postStripState(stripName, state) {
    return fetch("/glow", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ strip: stripName, state: state }),
    });
  }

  function buildControls(state) {
    if (dom.controlsBuilt) {
      return;
    }

    controlsRoot.innerHTML = "";

    state.strips.forEach((strip) => {
      const card = document.createElement("article");
      card.className = "simulator-control-card";
      card.dataset.stripName = strip.name;

      const title = document.createElement("h4");
      title.className = "simulator-control-title";
      title.textContent = strip.name;

      const meta = document.createElement("div");
      meta.className = "simulator-control-meta";
      meta.textContent = `${strip.start} - ${strip.stop - 1} | ${strip.size} px`;

      const actions = document.createElement("div");
      actions.className = "simulator-control-actions";

      const start = document.createElement("button");
      start.type = "button";
      start.className = "simulator-action simulator-action-start";
      start.textContent = "Play";
      start.addEventListener("click", () => postStripState(strip.name, "on"));

      const stop = document.createElement("button");
      stop.type = "button";
      stop.className = "simulator-action simulator-action-stop";
      stop.textContent = "Stop";
      stop.addEventListener("click", () => postStripState(strip.name, "off"));

      actions.appendChild(start);
      actions.appendChild(stop);
      card.appendChild(title);
      card.appendChild(meta);
      card.appendChild(actions);

      bindHover(card, strip.name);
      controlsRoot.appendChild(card);
    });

    document.querySelectorAll(".simulator-global-actions [data-strip='__all__']").forEach((button) => {
      button.addEventListener("click", () => {
        const stateName = button.dataset.state;
        state.strips.forEach((strip) => postStripState(strip.name, stateName));
      });
    });

    dom.controlsBuilt = true;
  }

  function buildBookshelf(state) {
    dom.bookshelfLeds = [];
    bookshelfRoot.innerHTML = "";

    if (!state.boxes.length) {
      const empty = document.createElement("div");
      empty.className = "simulator-empty";
      empty.textContent = "No simulator boxes configured. Add glow.simulator.boxes to settings.toml.";
      bookshelfRoot.appendChild(empty);
      return;
    }

    state.boxes.forEach((box) => {
      const boxNode = document.createElement("section");
      boxNode.className = "simulator-box";
      boxNode.style.left = `${box.x}%`;
      boxNode.style.top = `${box.y}%`;
      boxNode.style.width = `${box.width}%`;
      boxNode.style.height = `${box.height}%`;

      const title = document.createElement("h4");
      title.className = "simulator-box-title";
      title.textContent = box.label;
      boxNode.appendChild(title);

      state.strips
        .filter((strip) => strip.box_id === box.id)
        .forEach((strip) => {
          const segment = document.createElement("div");
          segment.className = "simulator-segment";

          const label = document.createElement("div");
          const labelEdge = strip.path === "perimeter" ? "top" : (strip.edge || "bottom");
          label.className = `simulator-segment-label edge-${labelEdge}`;
          if (strip.path === "perimeter") {
            label.classList.add("is-perimeter");
          }
          label.textContent = `${strip.name} · ${strip.start}-${strip.stop - 1}`;
          segment.appendChild(label);

          const count = strip.stop - strip.start;
          const positions = strip.path === "perimeter"
            ? perimeterLedPositions(box, strip.edge, count, Boolean(strip.reverse))
            : strip.path === "u"
              ? uShapeLedPositions(box, count, Boolean(strip.reverse))
              : ledPositions(strip.edge || "bottom", count, Boolean(strip.reverse));

          for (let index = 0; index < count; index += 1) {
            const led = document.createElement("span");
            led.className = "sim-led";
            led.style.left = `${positions[index].x * 100}%`;
            led.style.top = `${positions[index].y * 100}%`;
            led.title = `${strip.name} #${strip.start + index}`;
            segment.appendChild(led);
            dom.bookshelfLeds[strip.start + index] = led;
          }

          bindHover(segment, strip.name);
          boxNode.appendChild(segment);
        });

      bookshelfRoot.appendChild(boxNode);
    });
  }

  function buildStripInspector(state) {
    dom.trackLeds = [];
    stripTrackRoot.innerHTML = "";
    stripLegendRoot.innerHTML = "";

    state.pixels.forEach((_, index) => {
      const strip = stripByIndex(state.strips, index);
      const led = document.createElement("span");
      led.className = "sim-track-led";
      led.title = strip ? `${strip.name} #${index}` : `LED #${index}`;

      if (strip) {
        led.dataset.stripName = strip.name;
        if (index === strip.start) {
          led.classList.add("is-boundary-start");
        }
        if (index === strip.stop - 1) {
          led.classList.add("is-boundary-stop");
        }
        bindHover(led, strip.name);
      }

      stripTrackRoot.appendChild(led);
      dom.trackLeds[index] = led;
    });

    state.strips.forEach((strip) => {
      const card = document.createElement("article");
      card.className = "simulator-legend-card";

      const title = document.createElement("h4");
      title.className = "simulator-legend-title";
      title.textContent = strip.name;

      const meta = document.createElement("div");
      meta.className = "simulator-legend-meta";
      const boxMeta = strip.box_id
        ? ` | ${strip.box_id}:${strip.path}${strip.edge ? `:${strip.edge}` : ""}`
        : "";
      meta.textContent = `${strip.start}-${strip.stop - 1}${boxMeta}`;

      card.appendChild(title);
      card.appendChild(meta);
      bindHover(card, strip.name);
      stripLegendRoot.appendChild(card);
    });
  }

  function buildScene(state) {
    if (dom.sceneBuilt) {
      return;
    }

    buildBookshelf(state);
    buildStripInspector(state);
    dom.sceneBuilt = true;
  }

  function updatePixels(state) {
    const brightness = state.brightness;
    state.pixels.forEach((pixel, index) => {
      const color = scaledColor(pixel, brightness);
      const bookshelfLed = dom.bookshelfLeds[index];
      const trackLed = dom.trackLeds[index];

      if (bookshelfLed) {
        bookshelfLed.style.background = color;
      }
      if (trackLed) {
        trackLed.style.background = color;
      }
    });
  }

  function renderFrameMeta(state) {
    setText(frameIdRoot, String(state.frame_id || 0));
    const timestamp = state.timestamp ? new Date(state.timestamp * 1000).toLocaleTimeString() : "No frame yet";
    setText(frameMetaRoot, `${state.pixel_count || 0} pixels · brightness ${state.brightness || 255} · ${timestamp}`);
  }

  function render(state) {
    currentState = state;
    buildControls(state);
    buildScene(state);
    renderFrameMeta(state);
    updatePixels(state);
    setHighlight(pinnedStripName || activeStripName);
  }

  function refresh() {
    if (refreshInFlight) {
      return;
    }

    refreshInFlight = true;
    fetch("/simulator/state")
      .then((response) => response.json())
      .then((state) => {
        if (state.frame_id !== currentState.frame_id || state.brightness !== currentState.brightness) {
          render(state);
        } else {
          renderFrameMeta(state);
        }
      })
      .catch((error) => {
        setText(frameMetaRoot, `Simulator fetch failed: ${error}`);
      })
      .finally(() => {
        refreshInFlight = false;
      });
  }

  render(bootstrap);
  window.setInterval(refresh, POLL_INTERVAL_MS);
})();
