import React, { useRef, useEffect } from 'react';

const SimulationCanvas = ({ bodies, scale }) => {
  const canvasRef = useRef(null);
  const animationRef = useRef(null);
  
  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    
    // Set canvas size
    const resizeCanvas = () => {
      const container = canvas.parentElement;
      canvas.width = container.clientWidth;
      canvas.height = container.clientHeight;
    };
    
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);
    
    // Animation loop
    const render = () => {
      const width = canvas.width;
      const height = canvas.height;
      const centerX = width / 2;
      const centerY = height / 2;
      const pixelsPerUnit = Math.min(width, height) / (scale * 2);
      
      // Clear canvas with gradient background
      const gradient = ctx.createRadialGradient(
        centerX, centerY, 0,
        centerX, centerY, Math.max(width, height) / 2
      );
      gradient.addColorStop(0, '#0f0f2a');
      gradient.addColorStop(1, '#050510');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, width, height);
      
      // Draw grid
      ctx.strokeStyle = 'rgba(50, 50, 100, 0.3)';
      ctx.lineWidth = 1;
      
      const gridSpacing = pixelsPerUnit * 0.5;
      for (let x = centerX % gridSpacing; x < width; x += gridSpacing) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = centerY % gridSpacing; y < height; y += gridSpacing) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }
      
      // Draw coordinate axes
      ctx.strokeStyle = 'rgba(100, 100, 150, 0.5)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, centerY);
      ctx.lineTo(width, centerY);
      ctx.moveTo(centerX, 0);
      ctx.lineTo(centerX, height);
      ctx.stroke();
      
      // Draw bodies and trails
      bodies.forEach((body, index) => {
        const x = centerX + body.position[0] * pixelsPerUnit;
        const y = centerY - body.position[1] * pixelsPerUnit;
        
        // Draw trail
        if (body.trail && body.trail.length > 1) {
          ctx.beginPath();
          ctx.strokeStyle = body.color + '60';
          ctx.lineWidth = 2;
          
          const startIdx = Math.max(0, body.trail.length - 100);
          const trail = body.trail.slice(startIdx);
          
          trail.forEach((point, i) => {
            const tx = centerX + point[0] * pixelsPerUnit;
            const ty = centerY - point[1] * pixelsPerUnit;
            
            if (i === 0) {
              ctx.moveTo(tx, ty);
            } else {
              ctx.lineTo(tx, ty);
            }
          });
          ctx.stroke();
        }
        
        // Draw glow for larger bodies (stars)
        if (body.mass > 0.1) {
          const glowGradient = ctx.createRadialGradient(x, y, 0, x, y, body.radius * pixelsPerUnit * 3);
          glowGradient.addColorStop(0, body.color + '40');
          glowGradient.addColorStop(1, 'transparent');
          ctx.fillStyle = glowGradient;
          ctx.beginPath();
          ctx.arc(x, y, body.radius * pixelsPerUnit * 3, 0, Math.PI * 2);
          ctx.fill();
        }
        
        // Draw body
        const bodyRadius = Math.max(4, body.radius * pixelsPerUnit);
        
        // Body gradient
        const bodyGradient = ctx.createRadialGradient(
          x - bodyRadius * 0.3, y - bodyRadius * 0.3, 0,
          x, y, bodyRadius
        );
        bodyGradient.addColorStop(0, lightenColor(body.color, 30));
        bodyGradient.addColorStop(1, body.color);
        
        ctx.fillStyle = bodyGradient;
        ctx.beginPath();
        ctx.arc(x, y, bodyRadius, 0, Math.PI * 2);
        ctx.fill();
        
        // Draw body border
        ctx.strokeStyle = lightenColor(body.color, 50);
        ctx.lineWidth = 1;
        ctx.stroke();
        
        // Draw label
        ctx.fillStyle = '#ffffff';
        ctx.font = '12px "Space Grotesk", sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(body.name, x, y + bodyRadius + 15);
      });
      
      animationRef.current = requestAnimationFrame(render);
    };
    
    render();
    
    return () => {
      window.removeEventListener('resize', resizeCanvas);
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [bodies, scale]);
  
  return (
    <canvas 
      ref={canvasRef} 
      className="simulation-canvas"
    />
  );
};

// Helper function to lighten a hex color
function lightenColor(hex, percent) {
  const num = parseInt(hex.replace('#', ''), 16);
  const amt = Math.round(2.55 * percent);
  const R = Math.min(255, (num >> 16) + amt);
  const G = Math.min(255, ((num >> 8) & 0x00FF) + amt);
  const B = Math.min(255, (num & 0x0000FF) + amt);
  return `#${(0x1000000 + R * 0x10000 + G * 0x100 + B).toString(16).slice(1)}`;
}

export default SimulationCanvas;

