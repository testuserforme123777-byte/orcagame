// User-supplied pixel-art raccoon sheet, with its checkerboard removed.
// Embedded so the standalone HTML build does not need a separate image request.
const DATA = 'data:image/png;base64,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';
const sheet = typeof Image === 'undefined' ? null : new Image();
if (sheet) sheet.src = DATA;
const FRAMES = [
 {x:15.5,y:8.75,w:53.75,h:39.75},
 {x:99.75,y:3.25,w:55.25,h:50.75},
 {x:178,y:14.25,w:68.75,h:28.75},
 {x:11.25,y:69.25,w:62.25,h:34},
 {x:99.5,y:67,w:56,h:38.25},
 {x:178.75,y:68.25,w:67.25,h:35.75},
 {x:6.5,y:126.25,w:72,h:34.75},
 {x:100.5,y:118.25,w:53.75,h:50.75},
 {x:179.25,y:122.25,w:66.25,h:42.75}
];
// Build clean per-pose canvases once. The supplied sheet contains detached
// colored pixels/splash fragments around some poses; retain only the connected
// opaque silhouette for each character crop so those fragments cannot render.
const CLEAN_FRAMES = new Map();
function getCleanFrame(index, frame, sx, sy) {
  if (CLEAN_FRAMES.has(index)) return CLEAN_FRAMES.get(index);
  try {
    const canvas = typeof document !== 'undefined' ? document.createElement('canvas')
      : typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(Math.ceil(frame.w), Math.ceil(frame.h))
      : null;
    if (!canvas) return null;
    canvas.width = Math.ceil(frame.w);
    canvas.height = Math.ceil(frame.h);
    const clean = canvas.getContext('2d', { willReadFrequently: true });
    if (!clean) return null;
    clean.drawImage(sheet, sx, sy, frame.w, frame.h, 0, 0, canvas.width, canvas.height);
    const image = clean.getImageData(0, 0, canvas.width, canvas.height);
    const { data, width, height } = image;
    const visited = new Uint8Array(width * height);
    let largest = [];
    // Eight-way connectivity keeps diagonally touching pixel-art outlines intact.
    for (let start = 0; start < width * height; start++) {
      if (visited[start] || data[start * 4 + 3] < 16) continue;
      const component = [start];
      visited[start] = 1;
      for (let cursor = 0; cursor < component.length; cursor++) {
        const p = component[cursor], px = p % width, py = (p / width) | 0;
        for (let oy = -1; oy <= 1; oy++) for (let ox = -1; ox <= 1; ox++) {
          if (!ox && !oy) continue;
          const nx = px + ox, ny = py + oy;
          if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue;
          const n = ny * width + nx;
          if (!visited[n] && data[n * 4 + 3] >= 16) {
            visited[n] = 1;
            component.push(n);
          }
        }
      }
      if (component.length > largest.length) largest = component;
    }
    const keep = new Uint8Array(width * height);
    for (const p of largest) keep[p] = 1;
    for (let p = 0; p < width * height; p++) {
      if (!keep[p]) data[p * 4 + 3] = 0;
    }
    clean.putImageData(image, 0, 0);
    CLEAN_FRAMES.set(index, canvas);
    return canvas;
  } catch {
    // If pixel access is unavailable, still render the original crop.
    return null;
  }
}
export function drawRaccoonSprite(ctx,x,y,width,height,pose,facing=1,time=0,shielded=false,palette=null) {
  // Expose the selected palette on the canvas context even while the sprite
  // image is still loading (and in non-browser render/test environments).
  if (palette) { ctx.fillStyle = palette.body; ctx.strokeStyle = palette.fin; }
  if (!sheet || !sheet.complete || !sheet.naturalWidth) return false;
  // These are distinct illustrations, not animation cels. Cycling through them
  // as if they were consecutive frames makes the raccoon visibly jump between
  // unrelated body positions while swimming. Hold one matching sprite per
  // movement state and let the existing pose bob/rotation provide subtle motion.
  const poseName = pose?.name ?? 'idle';
  const index = poseName === 'swim' ? 4
    : poseName === 'swimUp' ? 7
    : poseName === 'swimDown' ? 8
    : poseName === 'jump' ? 1
    : poseName === 'fall' ? 8
    : 0;
  const frame=FRAMES[index], aspect=frame.w/frame.h;
  const dw=Math.min(width,height*aspect), dh=Math.min(height,width/aspect);
  const sx=(index%3)*85+frame.x, sy=Math.floor(index/3)*57+frame.y;
  ctx.save();
  ctx.translate(x+width/2,y+height/2+(pose?.bob??0));
  ctx.scale(facing<0?-1:1,1);
  ctx.rotate(pose?.rotation??0);
  ctx.scale(pose?.scale??1,pose?.scale??1);
  const cleanFrame = getCleanFrame(index, frame, sx, sy);
  if (cleanFrame) ctx.drawImage(cleanFrame,0,0,cleanFrame.width,cleanFrame.height,-dw/2,-dh/2,dw,dh);
  else ctx.drawImage(sheet,sx,sy,frame.w,frame.h,-dw/2,-dh/2,dw,dh);
  if(shielded){ctx.strokeStyle='rgba(125,231,255,.82)';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,0,width*.53,height*.64,0,0,Math.PI*2);ctx.stroke();}
  ctx.restore();
  return true;
}
