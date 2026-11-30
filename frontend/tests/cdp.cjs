const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

class ChromeQA {
  constructor(browser, socket, profile, debugPort) {
    this.browser = browser;
    this.socket = socket;
    this.profile = profile;
    this.debugPort = debugPort;
    this.sequence = 0;
    this.pending = new Map();
    this.listeners = new Map();
    this.errors = [];
    this.failedRequests = [];
    socket.addEventListener('message', event => {
      const message = JSON.parse(event.data);
      if (message.method === 'Runtime.exceptionThrown') this.errors.push(message.params.exceptionDetails);
      if (message.method === 'Network.loadingFailed') this.failedRequests.push(message.params);
      for (const listener of this.listeners.get(message.method) || []) listener(message.params);
      if (!message.id) return;
      const entry = this.pending.get(message.id);
      if (!entry) return;
      this.pending.delete(message.id);
      clearTimeout(entry.timer);
      message.error ? entry.reject(new Error(JSON.stringify(message.error))) : entry.resolve(message.result);
    });
    socket.addEventListener('close', () => {
      for (const entry of this.pending.values()) { clearTimeout(entry.timer); entry.reject(new Error('CDP socket closed')); }
      this.pending.clear();
    });
  }

  static async launch(options = {}) {
    const outputDirectory = options.outputDirectory || fs.mkdtempSync(path.join(os.tmpdir(), 'tongzhu-cdp-'));
    fs.mkdirSync(outputDirectory, {recursive: true});
    const profile = fs.mkdtempSync(path.join(outputDirectory, 'qa-cdp-profile-'));
    const executable = options.executable || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
    const browser = spawn(executable, [
      '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
      '--disable-background-networking', '--remote-debugging-port=0',
      '--user-data-dir=' + profile, 'about:blank',
    ], {windowsHide: true, stdio: 'ignore'});
    let launchError;
    browser.once('error', error => { launchError = error; });
    const portFile = path.join(profile, 'DevToolsActivePort');
    try {
      for (let i = 0; i < 100 && !fs.existsSync(portFile); i++) {
        if (launchError) throw launchError;
        if (browser.exitCode !== null) throw new Error('Chrome exited: ' + browser.exitCode);
        await delay(100);
      }
      if (!fs.existsSync(portFile)) throw new Error('Chrome DevTools port did not appear');
      const debugPort = Number(fs.readFileSync(portFile, 'utf8').split(String.fromCharCode(10))[0].trim());
      const response = await fetch('http://127.0.0.1:' + debugPort + '/json/new?about:blank', {method: 'PUT'});
      if (!response.ok) throw new Error('CDP target request failed: ' + response.status);
      const target = await response.json();
      const socket = new WebSocket(target.webSocketDebuggerUrl);
      await new Promise((resolve, reject) => {
        socket.addEventListener('open', resolve, {once: true});
        socket.addEventListener('error', reject, {once: true});
      });
      const qa = new ChromeQA(browser, socket, profile, debugPort);
      await qa.call('Page.enable');
      await qa.call('Runtime.enable');
      await qa.call('Network.enable');
      return qa;
    } catch (error) { browser.kill(); throw error; }
  }

  call(method, params = {}, timeout = 15000) {
    return new Promise((resolve, reject) => {
      const id = ++this.sequence;
      const timer = setTimeout(() => { this.pending.delete(id); reject(new Error('CDP timeout: ' + method)); }, timeout);
      this.pending.set(id, {resolve, reject, timer});
      this.socket.send(JSON.stringify({id, method, params}));
    });
  }

  event(method, timeout = 10000) {
    return new Promise((resolve, reject) => {
      const list = this.listeners.get(method) || new Set();
      this.listeners.set(method, list);
      const listener = value => { clearTimeout(timer); list.delete(listener); resolve(value); };
      const timer = setTimeout(() => { list.delete(listener); reject(new Error('Event timeout: ' + method)); }, timeout);
      list.add(listener);
    });
  }

  async goto(url) {
    const current = await this.eval('location.href');
    const target = new URL(url, current);
    const source = new URL(current);
    if (target.origin === source.origin && target.pathname === source.pathname && target.search === source.search && target.hash !== source.hash) {
      await this.eval(hash => { location.hash = hash; }, target.hash);
      await this.eval('new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))');
      return this.eval('location.href');
    }
    const loaded = this.event('Page.loadEventFired');
    const navigation = await this.call('Page.navigate', {url});
    if (navigation.errorText) throw new Error(navigation.errorText);
    await loaded;
    return this.eval('location.href');
  }

  async eval(expression, ...args) {
    const source = typeof expression === 'function' ? '(' + expression.toString() + ')(' + args.map(value => JSON.stringify(value)).join(',') + ')' : expression;
    const result = await this.call('Runtime.evaluate', {expression: source, returnByValue: true, awaitPromise: true, userGesture: true});
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result.value;
  }

  async waitFor(expression, timeout = 10000) {
    const until = Date.now() + timeout;
    while (Date.now() < until) { if (await this.eval(expression)) return; await delay(100); }
    throw new Error('Condition timeout: ' + expression);
  }

  async click(selector) {
    const point = await this.eval(selector => {
      const element = document.querySelector(selector);
      if (!element) throw new Error('Missing element: ' + selector);
      if (element.disabled) throw new Error('Disabled element: ' + selector);
      element.scrollIntoView({block: 'center', inline: 'nearest'});
      const rect = element.getBoundingClientRect();
      if (!rect.width || !rect.height) throw new Error('Hidden element: ' + selector);
      return {x: rect.x + rect.width / 2, y: rect.y + rect.height / 2};
    }, selector);
    await this.call('Input.dispatchMouseEvent', {type: 'mousePressed', button: 'left', clickCount: 1, ...point});
    await this.call('Input.dispatchMouseEvent', {type: 'mouseReleased', button: 'left', clickCount: 1, ...point});
  }

  async fill(selector, value) {
    return this.eval((selector, value) => {
      const element = document.querySelector(selector);
      if (!element) throw new Error('Missing element: ' + selector);
      element.focus();
      if (element.type === 'checkbox' || element.type === 'radio') {
        if (element.checked !== Boolean(value)) element.click();
      } else {
        const prototype = element.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : element.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
        Object.getOwnPropertyDescriptor(prototype, 'value').set.call(element, String(value));
        element.dispatchEvent(new Event('input', {bubbles: true}));
        element.dispatchEvent(new Event('change', {bubbles: true}));
      }
      return element.type === 'checkbox' || element.type === 'radio' ? element.checked : element.value;
    }, selector, value);
  }

  async form(values) { for (const [selector, value] of Object.entries(values)) await this.fill(selector, value); }

  async device({width = 1366, height = 900, mobile = false, deviceScaleFactor = 1} = {}) {
    await this.call('Emulation.setDeviceMetricsOverride', {width, height, mobile, deviceScaleFactor});
    await this.call('Emulation.setTouchEmulationEnabled', {enabled: mobile});
  }

  async cookies() { return (await this.call('Network.getAllCookies')).cookies; }
  async clearCookies() { await this.call('Network.clearBrowserCookies'); }

  async screenshot(destination, {fullPage = true} = {}) {
    const result = await this.call('Page.captureScreenshot', {format: 'png', captureBeyondViewport: fullPage});
    fs.writeFileSync(destination, Buffer.from(result.data, 'base64'));
    return destination;
  }

  async close() {
    try { await this.call('Browser.close'); } catch {}
    this.socket.close();
    if (this.browser.exitCode === null) this.browser.kill();
  }
}

module.exports = {ChromeQA, delay};
