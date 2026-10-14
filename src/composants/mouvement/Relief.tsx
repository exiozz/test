"use client";

import { useEffect, useRef } from "react";
import type { Media } from "@/lib/medias";

/**
 * Relief : donne de la profondeur à une illustration plate à partir d'une
 * carte de profondeur (clair = proche, sombre = loin). Chaque pixel est
 * décalé proportionnellement à sa profondeur en fonction du pointeur, ce
 * qui fait tourner la tête du gorille quand la souris passe — à la main,
 * sans bibliothèque 3D : un canvas WebGL et un shader de dix lignes.
 *
 * Le canvas se superpose à l'image statique rendue par le serveur et ne
 * s'affiche qu'une fois les deux textures chargées ; sans script, sans
 * WebGL ou sous prefers-reduced-motion, l'image statique reste seule.
 */
export function Relief({
  media,
  profondeur,
  position = "50% 50%",
  force = 0.045,
  className,
}: {
  media: Media;
  /** Chemin public de la carte de profondeur, aux proportions de l'image. */
  profondeur: string;
  /** Point d'ancrage du recadrage, comme object-position. */
  position?: string;
  /** Amplitude du décalage, en fraction de la largeur. */
  force?: number;
  className?: string;
}) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const gl = canvas.getContext("webgl", { antialias: false, alpha: false, powerPreference: "low-power" });
    if (!gl) return;

    const ancrage = position.split(" ").map((v) => parseFloat(v) / 100) as [number, number];
    const rapportImage = media.largeur / media.hauteur;

    const programme = compiler(gl);
    if (!programme) return;
    gl.useProgram(programme);

    const sommets = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, sommets);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const aPosition = gl.getAttribLocation(programme, "aPosition");
    gl.enableVertexAttribArray(aPosition);
    gl.vertexAttribPointer(aPosition, 2, gl.FLOAT, false, 0, 0);

    const uSouris = gl.getUniformLocation(programme, "uSouris");
    const uForce = gl.getUniformLocation(programme, "uForce");
    const uEchelle = gl.getUniformLocation(programme, "uEchelle");
    const uAncrage = gl.getUniformLocation(programme, "uAncrage");
    gl.uniform1i(gl.getUniformLocation(programme, "uImage"), 0);
    gl.uniform1i(gl.getUniformLocation(programme, "uProfondeur"), 1);
    gl.uniform1f(uForce, force);

    let pret = 0;
    let cible: [number, number] = [0, 0];
    let courant: [number, number] = [0, 0];
    let image: number | null = null;
    let actif = true;

    const src = media.locale ? media.src : `/_next/image?url=${encodeURIComponent(media.src)}&w=1920&q=75`;
    const textures = [charger(gl, 0, src), charger(gl, 1, profondeur)];
    Promise.all(textures).then((ok) => {
      if (!actif || ok.some((t) => !t)) return;
      pret = 1;
      canvas.dataset.pret = "true";
      dessiner();
    });

    // Recadrage « cover » : l'échelle des uv compense la différence de
    // proportions entre le canvas et l'image, l'ancrage place le reste.
    function cadrer() {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      const l = Math.round(canvas!.clientWidth * dpr);
      const h = Math.round(canvas!.clientHeight * dpr);
      if (canvas!.width !== l || canvas!.height !== h) {
        canvas!.width = l;
        canvas!.height = h;
        gl!.viewport(0, 0, l, h);
      }
      const rapportCanvas = l / h;
      // Légère réserve sur les bords, où le décalage irait chercher hors
      // de l'image.
      const marge = 1 - force;
      if (rapportCanvas > rapportImage) {
        gl!.uniform2f(uEchelle, marge, (rapportImage / rapportCanvas) * marge);
      } else {
        gl!.uniform2f(uEchelle, (rapportCanvas / rapportImage) * marge, marge);
      }
      gl!.uniform2f(uAncrage, ancrage[0], ancrage[1]);
    }

    function dessiner() {
      image = null;
      if (!pret) return;
      cadrer();
      courant = [courant[0] + (cible[0] - courant[0]) * 0.08, courant[1] + (cible[1] - courant[1]) * 0.08];
      gl!.uniform2f(uSouris, courant[0], courant[1]);
      gl!.drawArrays(gl!.TRIANGLE_STRIP, 0, 4);
      if (Math.abs(cible[0] - courant[0]) > 0.001 || Math.abs(cible[1] - courant[1]) > 0.001) {
        image = requestAnimationFrame(dessiner);
      }
    }

    function demander() {
      if (image === null && pret) image = requestAnimationFrame(dessiner);
    }

    // La souris est lue sur tout le bandeau, pas seulement sur le canvas :
    // le titre et les boutons le recouvrent en partie.
    const zone = canvas.parentElement?.closest("section") ?? canvas;
    const surPointeur = (e: PointerEvent) => {
      if (e.pointerType === "touch") return;
      const r = zone.getBoundingClientRect();
      cible = [((e.clientX - r.left) / r.width) * 2 - 1, ((e.clientY - r.top) / r.height) * 2 - 1];
      demander();
    };
    const surSortie = () => {
      cible = [0, 0];
      demander();
    };
    // Au doigt, c'est le défilement qui fait tourner la tête, doucement.
    const surDefilement = () => {
      if (window.matchMedia("(pointer: fine)").matches) return;
      cible = [0, Math.max(-1, Math.min(1, window.scrollY / window.innerHeight)) * 0.8];
      demander();
    };

    zone.addEventListener("pointermove", surPointeur as EventListener);
    zone.addEventListener("pointerleave", surSortie);
    window.addEventListener("scroll", surDefilement, { passive: true });
    window.addEventListener("resize", demander);

    return () => {
      actif = false;
      if (image !== null) cancelAnimationFrame(image);
      zone.removeEventListener("pointermove", surPointeur as EventListener);
      zone.removeEventListener("pointerleave", surSortie);
      window.removeEventListener("scroll", surDefilement);
      window.removeEventListener("resize", demander);
    };
  }, [media, profondeur, position, force]);

  return (
    <canvas
      ref={ref}
      aria-hidden="true"
      className={className}
      data-pret="false"
    />
  );
}

const sourceSommet = `
attribute vec2 aPosition;
varying vec2 vUv;
void main() {
  vUv = aPosition * 0.5 + 0.5;
  gl_Position = vec4(aPosition, 0.0, 1.0);
}`;

const sourceFragment = `
precision mediump float;
varying vec2 vUv;
uniform sampler2D uImage;
uniform sampler2D uProfondeur;
uniform vec2 uSouris;
uniform vec2 uEchelle;
uniform vec2 uAncrage;
uniform float uForce;
void main() {
  // Repère image, origine en haut à gauche comme object-position.
  vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
  uv = (uv - uAncrage) * uEchelle + uAncrage;
  float profondeur = texture2D(uProfondeur, uv).r;
  vec2 decalage = uSouris * uForce * (profondeur - 0.5);
  gl_FragColor = texture2D(uImage, uv + decalage);
}`;

function compiler(gl: WebGLRenderingContext): WebGLProgram | null {
  const faire = (type: number, source: string) => {
    const s = gl.createShader(type);
    if (!s) return null;
    gl.shaderSource(s, source);
    gl.compileShader(s);
    return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
  };
  const vs = faire(gl.VERTEX_SHADER, sourceSommet);
  const fs = faire(gl.FRAGMENT_SHADER, sourceFragment);
  const p = gl.createProgram();
  if (!vs || !fs || !p) return null;
  gl.attachShader(p, vs);
  gl.attachShader(p, fs);
  gl.linkProgram(p);
  return gl.getProgramParameter(p, gl.LINK_STATUS) ? p : null;
}

function charger(gl: WebGLRenderingContext, unite: number, src: string): Promise<boolean> {
  return new Promise((resoudre) => {
    const img = new Image();
    img.onload = () => {
      const t = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + unite);
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
      resoudre(true);
    };
    img.onerror = () => resoudre(false);
    img.src = src;
  });
}
