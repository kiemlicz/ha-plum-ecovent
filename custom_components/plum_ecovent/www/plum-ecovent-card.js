// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: f, getOwnPropertySymbols: p, getPrototypeOf: ee } = Object, m = globalThis, h = m.trustedTypes, te = h ? h.emptyScript : "", ne = m.reactiveElementPolyfillSupport, g = (e, t) => e, _ = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? te : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, v = (e, t) => !l(e, t), y = {
	attribute: !0,
	type: String,
	converter: _,
	reflect: !1,
	useDefault: !1,
	hasChanged: v
};
Symbol.metadata ??= Symbol("metadata"), m.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var b = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = y) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? y;
	}
	static _$Ei() {
		if (this.hasOwnProperty(g("elementProperties"))) return;
		let e = ee(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(g("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(g("properties"))) {
			let e = this.properties, t = [...f(e), ...p(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? _ : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? _ : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? v)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
b.elementStyles = [], b.shadowRootOptions = { mode: "open" }, b[g("elementProperties")] = /* @__PURE__ */ new Map(), b[g("finalized")] = /* @__PURE__ */ new Map(), ne?.({ ReactiveElement: b }), (m.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var x = globalThis, S = (e) => e, C = x.trustedTypes, w = C ? C.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, T = "$lit$", E = `lit$${Math.random().toFixed(9).slice(2)}$`, D = "?" + E, re = `<${D}>`, O = document, k = () => O.createComment(""), A = (e) => e === null || typeof e != "object" && typeof e != "function", j = Array.isArray, ie = (e) => j(e) || typeof e?.[Symbol.iterator] == "function", M = "[ 	\n\f\r]", N = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, P = /-->/g, ae = />/g, F = RegExp(`>|${M}(?:([^\\s"'>=/]+)(${M}*=${M}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), I = /'/g, L = /"/g, R = /^(?:script|style|textarea|title)$/i, z = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), B = z(1), V = z(2), H = Symbol.for("lit-noChange"), U = Symbol.for("lit-nothing"), W = /* @__PURE__ */ new WeakMap(), G = O.createTreeWalker(O, 129);
function K(e, t) {
	if (!j(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return w === void 0 ? t : w.createHTML(t);
}
var oe = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = N;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === N ? c[1] === "!--" ? o = P : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = F) : (R.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = F) : o = ae : o === F ? c[0] === ">" ? (o = i ?? N, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? F : c[3] === "\"" ? L : I) : o === L || o === I ? o = F : o === P || o === ae ? o = N : (o = F, i = void 0);
		let d = o === F && e[t + 1].startsWith("/>") ? " " : "";
		a += o === N ? n + re : l >= 0 ? (r.push(s), n.slice(0, l) + T + n.slice(l) + E + d) : n + E + (l === -2 ? t : d);
	}
	return [K(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, q = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = oe(t, n);
		if (this.el = e.createElement(l, r), G.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = G.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(T)) {
					let t = u[o++], n = i.getAttribute(e).split(E), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? ce : r[1] === "?" ? le : r[1] === "@" ? ue : X
					}), i.removeAttribute(e);
				} else e.startsWith(E) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (R.test(i.tagName)) {
					let e = i.textContent.split(E), t = e.length - 1;
					if (t > 0) {
						i.textContent = C ? C.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], k()), G.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], k());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === D) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(E, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += E.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = O.createElement("template");
		return n.innerHTML = e, n;
	}
};
function J(e, t, n = e, r) {
	if (t === H) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = A(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = J(e, i._$AS(e, t.values), i, r)), t;
}
var se = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? O).importNode(t, !0);
		G.currentNode = r;
		let i = G.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new Y(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new de(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = G.nextNode(), a++);
		}
		return G.currentNode = O, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, Y = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = U, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = J(this, e, t), A(e) ? e === U || e == null || e === "" ? (this._$AH !== U && this._$AR(), this._$AH = U) : e !== this._$AH && e !== H && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? ie(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== U && A(this._$AH) ? this._$AA.nextSibling.data = e : this.T(O.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = q.createElement(K(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new se(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = W.get(e.strings);
		return t === void 0 && W.set(e.strings, t = new q(e)), t;
	}
	k(t) {
		j(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(k()), this.O(k()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = S(e).nextSibling;
			S(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, X = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = U, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = U;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = J(this, e, t, 0), a = !A(e) || e !== this._$AH && e !== H, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = J(this, r[n + o], t, o), s === H && (s = this._$AH[o]), a ||= !A(s) || s !== this._$AH[o], s === U ? e = U : e !== U && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === U ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, ce = class extends X {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === U ? void 0 : e;
	}
}, le = class extends X {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== U);
	}
}, ue = class extends X {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = J(this, e, t, 0) ?? U) === H) return;
		let n = this._$AH, r = e === U && n !== U || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== U && (n === U || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, de = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		J(this, e);
	}
};
(0, x.litHtmlPolyfillSupport)?.(q, Y), (x.litHtmlVersions ??= []).push("3.3.3");
var fe = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new Y(t.insertBefore(k(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, Z = globalThis, Q = class extends b {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = fe(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return H;
	}
};
Q._$litElement$ = !0, Q.finalized = !0, Z.litElementHydrateSupport?.({ LitElement: Q }), (0, Z.litElementPolyfillSupport)?.({ LitElement: Q }), (Z.litElementVersions ??= []).push("4.2.2");
// src/types.ts
var pe = {
	intake_temperature: ["sensor", "intake_temperature"],
	supply_temperature: ["sensor", "supply_temperature"],
	extract_temperature: ["sensor", "extract_temperature"],
	exhaust_temperature: ["sensor", "exhaust_temperature"],
	supply_fan: ["sensor", "supply_fan"],
	extract_fan: ["sensor", "extract_fan"],
	supply_flow: ["sensor", "supply_flow"],
	supply_flow_preset: ["sensor", "supply_flow_preset"],
	extract_flow: ["sensor", "extract_flow"],
	extract_flow_preset: ["sensor", "extract_flow_preset"],
	supply_pressure: ["sensor", "supply_pressure"],
	extract_pressure: ["sensor", "extract_pressure"],
	co2: ["sensor", "co2"],
	humidity: ["sensor", "humidity"],
	efficiency: ["sensor", "heat_recovery_efficiency"],
	main_mode: ["sensor", "main_mode"],
	temporary_mode: ["sensor", "temporary_mode"],
	time_left: ["sensor", "temporary_mode_time_left"],
	heat_exchanger_control: ["sensor", "heat_exchanger_control"],
	filter_days: ["sensor", "filter_days_left"],
	bypass: ["binary_sensor", "bypass_open"],
	preheater: ["binary_sensor", "preheater"],
	filter_problem: ["binary_sensor", "filter_change_due"],
	flow_problem: ["binary_sensor", "flow_deficit"],
	co2_problem: ["binary_sensor", "co2_sensor_problem"],
	mode_select: ["select", "main_mode"],
	party: ["button", "party"],
	airing: ["button", "airing"],
	out: ["button", "out"],
	end_temporary: ["button", "end_temporary_mode"]
}, me = "plum_ecovent";
function $(e) {
	let t = /* @__PURE__ */ new Set();
	for (let n of Object.values(e.entities ?? {})) n.platform === "plum_ecovent" && n.device_id && t.add(n.device_id);
	return [...t];
}
function he(e, t, n = {}) {
	let r = {};
	for (let n of Object.values(e.entities ?? {})) {
		if (n.platform !== "plum_ecovent" || t && n.device_id !== t || !n.translation_key) continue;
		let e = n.entity_id.split(".")[0];
		for (let [t, [i, a]] of Object.entries(pe)) i === e && a === n.translation_key && !r[t] && (r[t] = n.entity_id);
	}
	return {
		...r,
		...n
	};
}
function ge(e, t) {
	let n = t ? e.states[t]?.state : void 0;
	if (n === void 0 || n === "unavailable" || n === "unknown" || n === "") return;
	let r = Number(n);
	return Number.isFinite(r) ? r : void 0;
}
function _e(e) {
	return !e || e <= 0 ? 0 : Math.min(6, Math.max(.4, 120 / e));
}
function ve(e) {
	return e < 800 ? "good" : e < 1e3 ? "fair" : e < 1400 ? "poor" : "bad";
}
// src/i18n.ts
var ye = {
	outdoor: "Outdoor air",
	supply: "Supply",
	extract: "Extract",
	exhaust: "Exhaust",
	efficiency: "Recovery",
	bypass: "Bypass open",
	preheater: "Preheater",
	filter: "Filter",
	days: "d",
	left: "left",
	problem_filter: "Change filters",
	problem_flow: "Air flow deficit",
	problem_co2: "CO2 sensor",
	party: "Party",
	airing: "Airing",
	out: "Out",
	end: "End",
	no_device: "Pick a Plum ecoVENT device in the card editor",
	device: "Device",
	title: "Title",
	compact: "Compact layout",
	show_controls: "Show controls",
	entities: "Entity overrides (role: entity_id)"
}, be = {
	outdoor: "Czerpnia",
	supply: "Nawiew",
	extract: "Wyciąg",
	exhaust: "Wyrzutnia",
	efficiency: "Odzysk",
	bypass: "Bypass otwarty",
	preheater: "Nagrzewnica",
	filter: "Filtry",
	days: "dni",
	left: "pozostało",
	problem_filter: "Wymień filtry",
	problem_flow: "Niedobór przepływu",
	problem_co2: "Czujnik CO2",
	party: "Party",
	airing: "Wietrzenie",
	out: "Wyjście",
	end: "Zakończ",
	no_device: "Wybierz urządzenie Plum ecoVENT w edytorze karty",
	device: "Urządzenie",
	title: "Tytuł",
	compact: "Układ kompaktowy",
	show_controls: "Pokaż sterowanie",
	entities: "Nadpisania encji (rola: entity_id)"
};
function xe(e, t) {
	return (e?.startsWith("pl") ? be : ye)[t];
}
// src/editor.ts
var Se = [
	{
		name: "device_id",
		selector: { device: { filter: { integration: me } } }
	},
	{
		name: "title",
		selector: { text: {} }
	},
	{
		name: "compact",
		selector: { boolean: {} }
	},
	{
		name: "show_controls",
		selector: { boolean: {} }
	},
	{
		name: "entities",
		selector: { object: {} }
	}
], Ce = class extends Q {
	static {
		this.properties = {
			hass: { attribute: !1 },
			_config: { state: !0 }
		};
	}
	setConfig(e) {
		this._config = e;
	}
	_changed(e) {
		e.stopPropagation(), this.dispatchEvent(new CustomEvent("config-changed", {
			detail: { config: e.detail.value },
			bubbles: !0,
			composed: !0
		}));
	}
	render() {
		return !this.hass || !this._config ? U : B`
      <ha-form
        .hass=${this.hass}
        .data=${this._config}
        .schema=${Se}
        .computeLabel=${(e) => xe(this.hass.language, e.name === "device_id" ? "device" : e.name)}
        @value-changed=${this._changed}
      ></ha-form>
    `;
	}
};
customElements.get("plum-ecovent-card-editor") || customElements.define("plum-ecovent-card-editor", Ce);
// src/plum-ecovent-card.ts
var we = "0.1.0", Te = /* @__PURE__ */ new Set([
	"off",
	"pause",
	"unavailable",
	"unknown"
]), Ee = [
	["filter_problem", "problem_filter"],
	["flow_problem", "problem_flow"],
	["co2_problem", "problem_co2"]
], De = "M 4 64 H 120 L 200 120 L 280 64 H 396", Oe = "M 396 176 H 280 L 200 120 L 120 176 H 4", ke = "M 120 64 C 150 18, 250 18, 280 64", Ae = class extends Q {
	constructor(...e) {
		super(...e), this._entities = {};
	}
	static {
		this.properties = {
			hass: { attribute: !1 },
			_config: { state: !0 }
		};
	}
	static getConfigElement() {
		return document.createElement("plum-ecovent-card-editor");
	}
	static getStubConfig(e) {
		return { device_id: $(e)[0] };
	}
	setConfig(e) {
		if (!e) throw Error("Invalid configuration");
		this._config = {
			show_controls: !1,
			compact: !1,
			...e
		};
	}
	getCardSize() {
		return this._config?.compact ? 5 : 7;
	}
	getGridOptions() {
		return {
			columns: 12,
			min_columns: 6,
			rows: this._config?.compact ? 5 : 7,
			min_rows: 4
		};
	}
	willUpdate(e) {
		if ((e.has("hass") || e.has("_config")) && this.hass && this._config) {
			let e = this._config.device_id ?? $(this.hass)[0];
			this._entities = he(this.hass, e, this._config.entities ?? {});
		}
	}
	_t(e) {
		return xe(this.hass?.language, e);
	}
	_state(e) {
		let t = this._entities[e];
		return t ? this.hass.states[t]?.state : void 0;
	}
	_num(e) {
		return ge(this.hass, this._entities[e]);
	}
	_label(e) {
		let t = this._entities[e], n = t ? this.hass.states[t] : void 0;
		return n ? this.hass.formatEntityState ? this.hass.formatEntityState(n) : n.state : "—";
	}
	_fmt(e, t = 0, n = "") {
		let r = this._num(e);
		return r === void 0 ? "—" : `${r.toFixed(t)}${n}`;
	}
	_moreInfo(e) {
		let t = this._entities[e];
		t && this.dispatchEvent(new CustomEvent("hass-more-info", {
			detail: { entityId: t },
			bubbles: !0,
			composed: !0
		}));
	}
	_press(e) {
		let t = this._entities[e];
		t && this.hass.callService("button", "press", { entity_id: t });
	}
	_selectMode(e) {
		let t = this._entities.mode_select;
		t && this.hass.callService("select", "select_option", {
			entity_id: t,
			option: e
		});
	}
	render() {
		if (!this.hass || !this._config) return U;
		if (!this._entities.supply_temperature && !this._entities.main_mode) return B`<ha-card><div class="empty">${this._t("no_device")}</div></ha-card>`;
		let e = !!this._config.compact;
		return B`
      <ha-card>
        ${this._config.title ? B`<div class="title">${this._config.title}</div>` : U} ${this._header()}
        ${this._diagram(e)} ${this._footer()} ${this._config.show_controls ? this._controls() : U}
      </ha-card>
    `;
	}
	_header() {
		let e = this._num("co2"), t = this._state("temporary_mode"), n = this._num("time_left");
		return B`
      <div class="header">
        <button class="chip" @click=${() => this._moreInfo("main_mode")}>
          <ha-icon icon="mdi:hvac"></ha-icon>${this._label("main_mode")}
        </button>
        ${t && t !== "off" && t !== "unavailable" ? B`<button class="chip accent" @click=${() => this._moreInfo("temporary_mode")}>
              <ha-icon icon="mdi:timer-outline"></ha-icon>${this._label("temporary_mode")}${n === void 0 ? U : B` · ${this._label("time_left")}`}
            </button>` : U}
        <span class="spacer"></span>
        ${e === void 0 ? this._entities.humidity ? B`<button class="chip" @click=${() => this._moreInfo("humidity")}>${this._fmt("humidity", 0, " %")}</button>` : U : B`<button class="chip co2 ${ve(e)}" @click=${() => this._moreInfo("co2")}>
              CO₂ ${e.toFixed(0)} ppm
            </button>`}
      </div>
    `;
	}
	_value(e, t, n, r, i = "value") {
		return V`<text class=${i} x=${n} y=${r} @click=${() => this._moreInfo(e)}>${t}</text>`;
	}
	_port(e, t, n, r, i, a) {
		return V`
      <g text-anchor=${n}>
        <text class="label" x=${e} y=${t}>${r}</text>
        ${this._value(i, this._fmt(i, 1, " °C"), e, t + 19, "temp")}
        ${a.map(([n, r], i) => this._value(n, r, e, t + 35 + i * 14))}
      </g>
    `;
	}
	_diagram(e) {
		let t = this._state("main_mode") ?? "unknown", n = !Te.has(t), r = this._num("supply_flow"), i = this._num("extract_flow"), a = n ? _e(r) : 0, o = n ? _e(i) : 0, s = this._state("bypass") === "on", c = this._state("preheater") === "on", l = this._num("supply_fan") ?? 0, u = this._num("extract_fan") ?? 0, d = (e, t) => `${this._fmt(e, 0)} / ${this._fmt(t, 0)} m³/h`, f = [["supply_flow", d("supply_flow", "supply_flow_preset")]], p = [["extract_flow", d("extract_flow", "extract_flow_preset")]];
		return e || (f.push(["supply_fan", `⟳ ${this._fmt("supply_fan", 0, " %")}`]), p.push(["extract_fan", `⟳ ${this._fmt("extract_fan", 0, " %")}`]), this._entities.supply_pressure && f.push(["supply_pressure", this._fmt("supply_pressure", 1, " Pa")]), this._entities.extract_pressure && p.push(["extract_pressure", this._fmt("extract_pressure", 1, " Pa")])), B`
      <svg class="diagram" viewBox="0 -56 400 ${e ? 300 : 326}" role="img" aria-label="recuperator">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M 0 0 L 10 5 L 0 10 z" class="arrowhead"></path>
          </marker>
        </defs>
        <rect class="housing" x="100" y="34" width="200" height="172" rx="14"></rect>
        <path class="duct" d=${De}></path>
        <path class="duct" d=${Oe}></path>
        <path class="duct bypass ${s ? "open" : ""}" d=${ke}></path>
        <path class="air fresh" d=${De} style="animation-duration:${a || 1}s"
          data-moving=${a ? "yes" : "no"} marker-end="url(#arrow)"></path>
        <path class="air stale" d=${Oe} style="animation-duration:${o || 1}s"
          data-moving=${o ? "yes" : "no"} marker-end="url(#arrow)"></path>
        ${s ? V`<path class="air bypass-air" d=${ke} style="animation-duration:${a || 1}s"
              data-moving=${a ? "yes" : "no"}></path>` : U}
        <polygon class="core" points="160,120 180,84 220,84 240,120 220,156 180,156"
          @click=${() => this._moreInfo("efficiency")}></polygon>
        <text class="core-label" x="200" y="116" text-anchor="middle">${this._t("efficiency")}</text>
        <text class="core-value" x="200" y="134" text-anchor="middle" @click=${() => this._moreInfo("efficiency")}>
          ${this._fmt("efficiency", 0, " %")}
        </text>
        <g class="fan" transform="translate(316 64)" @click=${() => this._moreInfo("supply_fan")}>
          <circle r="11"></circle>
          <path class="blades ${n && l > 0 ? "spin" : ""}"
            style="animation-duration:${Math.max(.3, 3 - l / 40)}s"
            d="M0 -8 Q4 -2 0 0 Q-4 -2 0 -8 M8 0 Q2 4 0 0 Q2 -4 8 0 M0 8 Q-4 2 0 0 Q4 2 0 8 M-8 0 Q-2 -4 0 0 Q-2 4 -8 0">
          </path>
        </g>
        <g class="fan" transform="translate(84 176)" @click=${() => this._moreInfo("extract_fan")}>
          <circle r="11"></circle>
          <path class="blades ${n && u > 0 ? "spin" : ""}"
            style="animation-duration:${Math.max(.3, 3 - u / 40)}s"
            d="M0 -8 Q4 -2 0 0 Q-4 -2 0 -8 M8 0 Q2 4 0 0 Q2 -4 8 0 M0 8 Q-4 2 0 0 Q4 2 0 8 M-8 0 Q-2 -4 0 0 Q-2 4 -8 0">
          </path>
        </g>
        ${this._entities.preheater ? V`<g class="heater ${c ? "on" : ""}" @click=${() => this._moreInfo("preheater")}>
              <rect x="56" y="55" width="22" height="18" rx="3"></rect>
              <path d="M61 69 q2 -4 0 -8 M67 69 q2 -4 0 -8 M73 69 q2 -4 0 -8"></path>
            </g>` : U}
        ${this._port(4, -40, "start", this._t("outdoor"), "intake_temperature", [])}
        ${this._port(396, -40, "end", this._t("supply"), "supply_temperature", f)}
        ${this._port(396, 200, "end", this._t("extract"), "extract_temperature", p)}
        ${this._port(4, 200, "start", this._t("exhaust"), "exhaust_temperature", [])}
        ${s ? V`<text class="tag" x="200" y="26" text-anchor="middle">${this._t("bypass")}</text>` : U}
        <text class="mode" x="200" y="196" text-anchor="middle" @click=${() => this._moreInfo("heat_exchanger_control")}>
          ${this._label("heat_exchanger_control")}
        </text>
      </svg>
    `;
	}
	_footer() {
		let e = this._num("filter_days"), t = Ee.filter(([e]) => this._state(e) === "on");
		return B`
      <div class="footer">
        ${e === void 0 ? U : B`<button class="chip ${e < 7 ? "warn" : ""}" @click=${() => this._moreInfo("filter_days")}>
              <ha-icon icon="mdi:air-filter"></ha-icon>${this._t("filter")}: ${e} ${this._t("days")}
            </button>`}
        ${t.map(([e, t]) => B`<button class="chip problem" @click=${() => this._moreInfo(e)}>
              <ha-icon icon="mdi:alert-circle-outline"></ha-icon>${this._t(t)}
            </button>`)}
      </div>
    `;
	}
	_controls() {
		let e = this._entities.mode_select, t = e ? this.hass.states[e] : void 0;
		return B`
      <div class="controls">
        <div class="row">
          ${(t?.attributes.options ?? []).map((e) => B`<button
                class="mode-button ${t?.state === e ? "active" : ""}"
                @click=${() => this._selectMode(e)}
              >
                ${t && this.hass.formatEntityState ? this.hass.formatEntityState(t, e) : e}
              </button>`)}
        </div>
        <div class="row">
          ${[
			"party",
			"airing",
			"out",
			"end_temporary"
		].filter((e) => this._entities[e]).map((e) => B`<button class="mode-button" @click=${() => this._press(e)}>
                  ${this._t(e === "end_temporary" ? "end" : e)}
                </button>`)}
        </div>
      </div>
    `;
	}
	static {
		this.styles = o`
    :host {
      --pe-fresh: var(--plum-ecovent-fresh-color, #3b82c4);
      --pe-supply: var(--plum-ecovent-supply-color, #2e9d5b);
      --pe-extract: var(--plum-ecovent-extract-color, #e08a1e);
      --pe-exhaust: var(--plum-ecovent-exhaust-color, #8d6e63);
      --pe-duct: var(--divider-color, rgba(127, 127, 127, 0.25));
    }
    ha-card {
      padding: 12px 12px 8px;
    }
    .title {
      font-size: 1.2em;
      font-weight: 500;
      padding: 0 4px 6px;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    .header,
    .footer,
    .row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .spacer {
      flex: 1;
    }
    .chip,
    .mode-button {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      border: 1px solid var(--divider-color);
      border-radius: 16px;
      padding: 3px 10px;
      background: var(--card-background-color, transparent);
      color: var(--primary-text-color);
      font: inherit;
      font-size: 0.85em;
      cursor: pointer;
    }
    .chip ha-icon {
      --mdc-icon-size: 16px;
    }
    .chip.accent {
      border-color: var(--accent-color);
    }
    .chip.co2.good {
      background: color-mix(in srgb, var(--success-color, #43a047) 18%, transparent);
    }
    .chip.co2.fair {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 18%, transparent);
    }
    .chip.co2.poor {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 38%, transparent);
    }
    .chip.co2.bad,
    .chip.problem {
      background: color-mix(in srgb, var(--error-color, #db4437) 25%, transparent);
    }
    .chip.warn {
      background: color-mix(in srgb, var(--warning-color, #ffa600) 30%, transparent);
    }
    .mode-button.active {
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
      border-color: var(--primary-color);
    }
    .controls {
      display: grid;
      gap: 6px;
      margin-top: 6px;
    }
    .diagram {
      width: 100%;
      display: block;
      margin: 4px 0;
      overflow: visible;
    }
    .housing {
      fill: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
      stroke: var(--divider-color);
      stroke-width: 1.5;
    }
    .duct {
      fill: none;
      stroke: var(--pe-duct);
      stroke-width: 14;
      stroke-linejoin: round;
    }
    .duct.bypass {
      stroke-width: 8;
      stroke-dasharray: 3 4;
    }
    .duct.bypass.open {
      stroke: color-mix(in srgb, var(--pe-fresh) 45%, transparent);
      stroke-dasharray: none;
    }
    .air {
      fill: none;
      stroke-width: 3;
      stroke-linecap: round;
      stroke-dasharray: 6 10;
      animation: flow linear infinite;
    }
    .air[data-moving="no"] {
      animation-play-state: paused;
      opacity: 0.45;
    }
    .air.fresh {
      stroke: var(--pe-fresh);
    }
    .air.stale {
      stroke: var(--pe-extract);
    }
    .air.bypass-air {
      stroke: var(--pe-fresh);
    }
    .arrowhead {
      fill: var(--secondary-text-color);
    }
    @keyframes flow {
      to {
        stroke-dashoffset: -32;
      }
    }
    .core {
      fill: var(--card-background-color, #fff);
      stroke: var(--primary-text-color);
      stroke-opacity: 0.5;
      stroke-width: 1.5;
      cursor: pointer;
    }
    .core-label,
    .label,
    .tag,
    .mode {
      fill: var(--secondary-text-color);
      font-size: 11px;
    }
    .core-value {
      fill: var(--primary-text-color);
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
    }
    .mode {
      cursor: pointer;
    }
    .temp {
      fill: var(--primary-text-color);
      font-size: 17px;
      font-weight: 600;
      cursor: pointer;
    }
    .value {
      fill: var(--primary-text-color);
      font-size: 12px;
      cursor: pointer;
    }
    .fan {
      cursor: pointer;
    }
    .fan circle {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .blades {
      fill: var(--secondary-text-color);
      transform-box: fill-box;
      transform-origin: center;
    }
    .blades.spin {
      animation: spin linear infinite;
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    .heater {
      cursor: pointer;
    }
    .heater rect {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .heater path {
      fill: none;
      stroke: var(--secondary-text-color);
      stroke-width: 1.5;
    }
    .heater.on rect {
      fill: color-mix(in srgb, var(--error-color, #db4437) 30%, transparent);
      stroke: var(--error-color, #db4437);
      filter: drop-shadow(0 0 4px var(--error-color, #db4437));
    }
    .heater.on path {
      stroke: var(--error-color, #db4437);
    }
    @media (prefers-reduced-motion: reduce) {
      .air,
      .blades.spin {
        animation: none;
      }
    }
  `;
	}
};
if (!customElements.get("plum-ecovent-card")) {
	customElements.define("plum-ecovent-card", Ae);
	let e = window;
	e.customCards = e.customCards ?? [], e.customCards.push({
		type: "plum-ecovent-card",
		name: "Plum ecoVENT",
		description: "Recuperator diagram for the Plum ecoVENT (ecoNET300) integration",
		preview: !0,
		documentationURL: "https://github.com/kiemlicz/ha-plum-ecovent"
	}), console.info(`%c PLUM-ECOVENT-CARD %c ${we} `, "background:#2e9d5b;color:#fff", "");
}
export { Ae as PlumEcoventCard };
