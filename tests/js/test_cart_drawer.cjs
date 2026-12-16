// Verify notice lifetime and native cart mutations with controlled RPC/timers.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const registry = {};
const timers = new Map();
let nextTimer = 0;
const sandbox = {
    publicWidget: {registry, Widget: {extend: methods => methods}},
    setTimeout: (callback, delay) => { timers.set(++nextTimer, {callback, delay}); return nextTimer; },
    clearTimeout: id => timers.delete(id),
};
const source = fs.readFileSync(path.resolve(__dirname, '../../static/src/js/t4_cart_drawer.js'), 'utf8')
    .replace(/^import .*;\r?$/gm, '');
vm.runInNewContext(source, sandbox);

async function run() {
    const image = {};
    const progress = {style: {}, offsetWidth: 100};
    const notice = {hidden: true, querySelector: selector => selector === 'img' ? image : progress};
    const content = {};
    const feedback = {textContent: ''};
    const counts = [];
    const widget = Object.assign({}, registry.T4CartDrawer, {
        el: {querySelector: selector => ({'.t4-cart-notice': notice, '.t4-cart-content': content,
            '.t4-cart-error': feedback}[selector])},
        _count: quantity => counts.push(quantity),
        $: () => ({prop: () => {}}),
    });
    widget._onAdded({detail: {cart_quantity: 2, product_id: 42}});
    assert.equal(notice.hidden, false);
    assert.equal(image.src, '/web/image/product.product/42/image_128');
    assert.equal(timers.size, 1);
    assert.equal([...timers.values()][0].delay, 4000);
    widget._onAdded({detail: {cart_quantity: 3, products: [{product_id: 43}]}});
    assert.equal(timers.size, 1, 'Repeated additions replace the previous close timer');
    assert.equal(image.src, '/web/image/product.product/43/image_128');
    [...timers.values()][0].callback();
    assert.equal(notice.hidden, true);
    widget._onAdded({detail: {cart_quantity: 0}});
    assert.equal(notice.hidden, true, 'An unsuccessful empty-cart response cannot show a notice');

    widget._rpc = async () => ({html: '<p>Cart</p>', cart_quantity: 3});
    await widget._refresh();
    assert.equal(content.innerHTML, '<p>Cart</p>');
    assert.equal(counts.at(-1), 3);
    const calls = [];
    const line = {dataset: {quantity: '2', productId: '42', lineId: '7'}};
    const event = {preventDefault() {}, currentTarget: {
        closest: () => line, classList: {contains: () => true}, dataset: {},
    }};
    widget._rpc = async args => { calls.push(args); return {}; };
    widget._refresh = async () => {};
    await widget._onQuantity(event);
    assert.equal(calls[0].route, '/shop/cart/update_json');
    assert.equal(calls[0].params.line_id, 7);
    assert.equal(calls[0].params.set_qty, 0, 'Remove uses the native cart route with quantity zero');
    widget._rpc = async () => { throw new Error('Offline'); };
    await widget._onQuantity(event);
    assert.match(feedback.textContent, /No pudimos actualizar/);
    assert.equal(widget._updating, false, 'A failed update leaves the controls usable');
    console.log('Cart drawer: timer reset, thumbnails, refresh, removal and failure recovery passed');
}
run().catch(error => { console.error(error); process.exitCode = 1; });
