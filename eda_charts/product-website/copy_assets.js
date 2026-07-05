const fs = require('fs');
const path = require('path');

const srcDir = path.join(__dirname, '../dashboard/dist/assets');
const destDir = path.join(__dirname, './dashboard/assets');

if (!fs.existsSync(destDir)){
    fs.mkdirSync(destDir, { recursive: true });
}

fs.readdirSync(srcDir).forEach(file => {
    const srcFile = path.join(srcDir, file);
    const destFile = path.join(destDir, file);
    fs.copyFileSync(srcFile, destFile);
    console.log(`Copied ${file} successfully.`);
});
