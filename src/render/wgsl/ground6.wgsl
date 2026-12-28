// The fourth mask channel follows the old watercourse.
fn mix6(s: Spot, w: ptr<function,array<half,9>>) {
  let clay = s.b.w;
  let dry = 1-s.a.r;
  let drift = smoothstep(.43,.77,s.a.g*.66+s.n1.g*.47+s.n2.r*.16);
  (*w)[0] = dry*(.64+.26*s.r)*(1-.86*clay);
  (*w)[1] = dry*clay*(1.07+.28*s.n1.a);
  (*w)[2] = dry*(1-clay)*(.21+.51*s.a.g+.31*(1-s.r));
  (*w)[3] = 0;
  (*w)[4] = 0;
  (*w)[6] = dry*(.16+.92*s.a.g*s.n1.r+.26*(1-s.b.b));
  (*w)[7] = dry*drift*(1.21-.44*clay);
  // what would only shine through faintly is not worth its pictures: three kinds of ground at most
  for (var i = 0; i < 8; i++) { if (i != 5) { (*w)[i] = max(0., (*w)[i]-.13); } }
}
// every kind of ground brings its grain; its colour comes from the desert (last6)
const MEAN6 = array<half, 9>(.099, .036, .066, .088, .152, .223, .223, .444, .211);
fn tint6(i: i32,c: half3,s: Spot) -> half3 { return c * (.20 / MEAN6[i]); }
fn last6(s: Spot,f: ptr<function,Face>) {
  let p = s.p; let l = lumah((*f).col); let grain = clamp(l * 5., .30, 2.0); let hue = ((*f).col / max(l, .01) - 1) * .16; let trail = smoothstep(.12, .85, s.b.z);
  // red sand, darker crust that nobody has stepped on, gravel that came down from the walls; the trail is packed pale where wheels run and loose between
  let crust = smoothstep(.50, .66, s.n1.b * .58 + s.n0.r * .42) * (1 - trail); let stony = smoothstep(.30, .75, s.a.g + (s.n1.a - .5) * .7) * (1 - .6 * trail); let low = smoothstep(.985, .90, s.N.z) * (1 - trail);
  var base = mix(half3(.455, .212, .098), half3(.560, .300, .152), smoothstep(.35, .70, s.n0.g * .5 + s.n1.r * .5)); base = mix(base, half3(.255, .118, .062), crust * .72); base = mix(base, half3(.400, .172, .078), low * .6); base = mix(base, half3(.375, .205, .122), stony * .6);
  let packed = mix(half3(.640, .385, .222), half3(.420, .185, .082), smoothstep(.22, .72, s.r)); base = mix(base, packed, trail * .85);
  (*f).col = base * (1 + hue) * mix(1., pow(grain, half(1.25)), mix(half(.92), half(.70), trail)) * (.90 + .20 * s.n2.g);
  if (s.b.z > .04 && s.a.r < .6 && s.dist < 130) {   // the dirt road: washboard, damp ruts, a stony middle, black marks of braking
    let d = lateral(p); let near6 = smoothstep(130.,55.,s.dist)*(1-s.a.r)*smoothstep(.04,.4,s.b.z);
    let i6 = s.n1.g*.6+s.n0.g*.4;
    let wash = smoothstep(.50,.66,i6)*smoothstep(40.,12.,s.dist);
    let along6 = dot(p,vec2f(1.9,1.1)); let ripple = half(sin(along6*2.4+f32(s.n1.r)*5.));
    (*f).col *= 1-near6*(.30*(1-s.r)+.10*wash*ripple);
    (*f).col = mix((*f).col,(*f).col*half3(.70,.62,.58),near6*smoothstep(.60,.76,s.n0.r*.5+s.n1.b*.5));
    (*f).col *= 1-near6*.34*stripe(abs(d)-1.05-.5*f32(s.n0.a-.5),.34,.16)*smoothstep(.42,.6,s.n1.a);
  }
  if (s.a.r>.1 && s.dist<178) {
    let d = lateral(p);
    let fw = length(s.px)+length(s.py)+.001;
    let tar = smoothstep(.66,.71,s.n1.a*.6+s.n2.b*.4);
    let paint6 = stripe(abs(d)-.145,.063,fw)*smoothstep(.36,.61,.45*s.n1.r+.55*s.n2.a);
    let grid = stripe(p.x+74,.21,fw)*half(smoothstep(8.,7.5,abs(d)));
    (*f).col *= 1-s.a.r*(.52*tar+.27*smoothstep(.47,.71,s.r));
    (*f).col = mix((*f).col,half3(.64,.415,.086),saturate(paint6*s.a.r*.74)*(1-tar));
    (*f).col = mix((*f).col,half3(.63,.58,.47),grid*.85);
  }
  let flat6 = s.b.w * smoothstep(.52, .70, s.n0.a * .5 + s.n1.g * .5) * (1 - trail) * smoothstep(.90, .97, s.N.z);   // cracked mud only where water once stood
  if (flat6>.05 && s.dist<46) {
    let q = p*5.2+vec2f(s.n2.xy-.5)*.26;
    let id = floor(q);
    var a = 9.; var b = 9.;
    for (var i=0; i<9; i++) {
      let u = id+vec2f(f32(i%3)-1,f32(i/3)-1);
      let v = u+.14+.72*vec2f(hash2(u),hash2(u+17.))-q;
      let d = dot(v,v);
      b = min(b,max(a,d)); a = min(a,d);
    }
    let e = b-a;
    let crack = half(smoothstep(.07,.008,e))*smoothstep(45.,8.,s.dist)*flat6;
    (*f).col *= 1-crack*.76;
    (*f).ro = .85;
  }
}
fn turf6(d:half)->half3 {return mix(half3(.330,.165,.078),half3(.430,.235,.110),d);}
fn wood6(u:half)->half3 {return half3(.330,.140,.060)*(.55+u);}
var<private> groove6: half;
fn stone6(c:half3,w:vec3f,s:Spot)->half3 {
  let warp = f32(2.6 * (s.n0.b - .5) + .9 * (s.n1.b - .5) + .25 * (s.n2.a - .5)); let q = bed6(w, warp); let film = half(varnish6(w)); let k = clamp(lumah(c) * 4.74, .28, 2.0); groove6 = half(q.w);
  let col = half3(q.rgb) * pow(k, half(1.18)) * (.86 + .28 * s.n1.r); return mix(col, half3(.085, .046, .036) * (.6 + .5 * k), film * .52) * (1 - .52 * groove6);
}
