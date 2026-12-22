module.exports = async (api) => {
  await api.sleep(600);
  const s = await api.eval(`localStorage.getItem('garage_v1')||''`);
  const fs = require('fs');
  fs.writeFileSync('_garage_dump.json', s, 'utf8');
  console.log('len', s.length);
  try {
    const g = JSON.parse(s);
    console.log('cars', g.cars.map(c => c.name + '|' + c.tpl + '|' + (c.entries||[]).length).join('\n'));
  } catch (e) { console.log('parse fail', String(e)); }
};
