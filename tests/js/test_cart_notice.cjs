// Native-widget adapter: no browser or network dependencies.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const sale = {};
const events = [];
const sandbox = {
    publicWidget: {registry: {WebsiteSale: {include: methods => Object.assign(sale, methods)}}},
    CustomEvent: class { constructor(type, options) { this.type = type; this.detail = options.detail; } },
};
const source = fs.readFileSync(path.resolve(__dirname, '../../static/src/js/t4_cart_notification.js'), 'utf8')
    .replace(/^import .*;\r?$/gm, '');
vm.runInNewContext(source, sandbox);

async function run() {
    let delegated = 0;
    const other = {_super() { delegated++; return 'native'; }, el: {closest: () => null}};
    assert.equal(sale._addToCartInPage.call(other, {}), 'native');
    assert.equal(delegated, 1);
    const rpc = [];
    const t4 = {
        el: {closest: () => ({}), dispatchEvent: ev => events.push(ev)},
        _rpc: async args => { rpc.push(args); return {cart_quantity: 2}; },
        _t4ShowWarning: () => {},
    };
    await sale._addToCartInPage.call(t4, {product_id: 42, add_qty: 1});
    assert.equal(rpc[0].params.force_create, true);
    assert.equal(rpc[0].params.display, false);
    assert.equal(events[0].type, 't4:cart-updated');
    assert.equal(events[0].detail.product_id, 42);
    t4._rpc = async () => { throw new Error('Offline'); };
    await assert.rejects(sale._addToCartInPage.call(t4, {product_id: 42}));
    assert.equal(events.length, 1, 'A failed add cannot show a success notice');
    console.log('Cart notice adapter: delegation, successful add and failed add passed');
}
run().catch(error => { console.error(error); process.exitCode = 1; });
