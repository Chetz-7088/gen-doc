/**
 * @fileoverview
 * Angular component that renders a flow diagram using Mermaid.js.
 *
 * The component reads a flow sequence from `sessionStorage` (key: `flow_sequence_data`),
 * extracts edges and errors, builds a Mermaid diagram definition and renders it.
 * It also provides basic zoom controls and error navigation.
 *
 * The component is deliberately lightweight and does not depend on any external
 * UI libraries beyond Angular's core modules.
 */

import {
  AfterViewInit,
  Component,
  ElementRef,
  OnInit,
  ViewChild,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import mermaid from 'mermaid';

/**
 * Represents a single step in the flow sequence.
 *
 * @property src - Source node identifier (optional).
 * @property dst - Destination node identifier (optional).
 * @property info - Human‑readable description of the step (optional).
 * @property proto - Protocol name associated with the step (optional).
 * @property frame - Frame number or identifier (optional).
 * @property is_failure - Flag indicating whether this step is a failure (optional).
 */
interface FlowItem {
  src?: string;
  dst?: string;
  info?: string;
  proto?: string;
  frame?: string | number;
  is_failure?: boolean;
}

/**
 * Describes an error edge extracted from the flow sequence.
 *
 * @property edgeNo - Sequential number of the edge in the diagram.
 * @property flowIndex - Index of the original flow item.
 * @property src - Source node identifier.
 * @property dst - Destination node identifier.
 * @property info - Description of the error.
 * @property proto - Protocol name associated with the error.
 */
interface ErrorItem {
  edgeNo: number;
  flowIndex: number;
  src: string;
  dst: string;
  info: string;
  proto: string;
}

/**
 * Describes a normal edge (including failures) used for rendering.
 *
 * @property edgeNo - Sequential number of the edge in the diagram.
 * @property flowIndex - Index of the original flow item.
 * @property proto - Protocol name associated with the edge.
 * @property frame - Frame identifier as a string.
 */
interface EdgeItem {
  edgeNo: number;
  flowIndex: number;
  proto: string;
  frame: string;
}

/**
 * Angular component that visualises a flow diagram using Mermaid.
 *
 * The component:
 *  - Loads flow data from session storage.
 *  - Generates a Mermaid graph definition.
 *  - Renders the graph inside the component's template.
 *  - Provides zoom in/out/reset functionality.
 *  - Allows the user to select an error and navigate to its location.
 *
 * @example
 * 
 * <app-flow-diagram></app-flow-diagram>
 * 
 */
@Component({
  selector: 'app-flow-diagram',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './flow-diagram.html',
})
export class FlowDiagram implements OnInit, AfterViewInit {
  /** Container element where Mermaid injects the generated SVG. */
  @ViewChild('mermaidContainer', { static: false })
  mermaidContainer!: ElementRef<HTMLDivElement>;

  /** Viewport element used for panning (not implemented in this minimal version). */
  @ViewChild('diagramViewport', { static: false })
  diagramViewport!: ElementRef<HTMLDivElement>;

  /** Canvas element that receives CSS transforms for zooming. */
  @ViewChild('diagramCanvas', { static: false })
  diagramCanvas!: ElementRef<HTMLDivElement>;

  /** Name of the report file (display only). */
  filename = '';

  /** Raw flow sequence loaded from session storage. */
  flowSequence: FlowItem[] = [];

  /** List of error edges extracted from the flow sequence. */
  errors: ErrorItem[] = [];

  /** Currently selected error index (null when none selected). */
  selectedErrorIndex: number | null = null;

  /** List of all edges (including failures) used for diagram generation. */
  edgeItems: EdgeItem[] = [];

  /** Current zoom factor applied to the diagram canvas. */
  zoomLevel = 1;

  /** Minimum allowed zoom factor. */
  private readonly MIN_ZOOM = 0.5;

  /** Maximum allowed zoom factor. */
  private readonly MAX_ZOOM = 2;

  /** Increment step for each zoom operation. */
  private readonly ZOOM_STEP = 0.1;

  /**
   * Creates a new instance of the component.
   *
   * @param router Angular router used for navigation (e.g., back button).
   */
  constructor(private router: Router) {}

  /**
   * Lifecycle hook that runs once after component construction.
   *
   * It reads the flow sequence from session storage, validates it,
   * and populates `flowSequence`, `edgeItems`, and `errors`.
   *
   * @throws Will log an error to the console if JSON parsing fails.
   */
  ngOnInit(): void {
    const storedData = sessionStorage.getItem('flow_sequence_data');

    if (!storedData) {
      console.warn('No flow sequence data found.');
      return;
    }

    try {
      const data = JSON.parse(storedData);

      this.filename = data.filename ?? 'Report';

      this.flowSequence = Array.isArray(data.flow_sequence)
        ? data.flow_sequence
        : [];

      let edgeNo = 0;

      this.errors = [];
      this.edgeItems = [];

      for (let index = 0; index < this.flowSequence.length; index++) {
        const item = this.flowSequence[index];

        if (!item.src || !item.dst) {
          continue;
        }

        edgeNo++;

        this.edgeItems.push({
          edgeNo,
          flowIndex: index,
          proto: item.proto ?? '',
          frame:
            item.frame !== undefined && item.frame !== null
              ? String(item.frame)
              : '',
        });

        if (item.is_failure !== true) {
          continue;
        }

        this.errors.push({
          edgeNo,
          flowIndex: index,
          src: item.src,
          dst: item.dst,
          info:
            item.info?.trim() ||
            `${item.proto ?? ''} message`.trim() ||
            'message',
          proto: item.proto ?? '',
        });
      }

      console.log('Flow sequence:', this.flowSequence);
      console.log('Flow errors:', this.errors);
    } catch (error) {
      console.error('Failed to parse flow sequence data:', error);

      this.filename = 'Report';
      this.flowSequence = [];
      this.errors = [];
      this.edgeItems = [];
    }
  }

  /**
   * Lifecycle hook that runs after the component's view has been fully initialized.
   *
   * It configures Mermaid and triggers the first diagram rendering.
   *
   * @returns A promise that resolves when rendering completes.
   */
  async ngAfterViewInit(): Promise<void> {
    mermaid.initialize({
      startOnLoad: false,
      theme: 'default',
      securityLevel: 'loose',
      maxTextSize: 500000,
      // Mermaid's default maxEdges is 50; we raise it to accommodate larger diagrams.
      maxEdges: 500,
    });

    await this.renderDiagram();
  }

  /**
   * Generates a Mermaid graph definition based on the current flow data.
   *
   * @returns A string containing a valid Mermaid diagram definition.
   *
   * @example
   * 
   * const definition = this.buildMermaidDefinition();
   * // definition might look like:
   * // graph TD
   * //   A -->|HTTP| B
   * //   linkStyle 0 stroke:red,stroke-width:2px
   * // 
   */
  private buildMermaidDefinition(): string {
    const lines: string[] = ['graph TD'];

    // Helper to escape node identifiers that may contain spaces or special characters.
    const escapeNode = (node: string): string => {
      const trimmed = node.trim();
      // If the identifier contains non‑alphanumeric characters, wrap it in quotes.
      return /^[a-zA-Z0-9_]+$/.test(trimmed) ? trimmed : `"${trimmed}"`;
    };

    // Keep track of which edge indices correspond to errors for styling.
    const errorEdgeIndices: number[] = [];

    for (let i = 0; i < this.flowSequence.length; i++) {
      const item = this.flowSequence[i];
      if (!item.src || !item.dst) {
        continue;
      }

      const src = escapeNode(item.src);
      const dst = escapeNode(item.dst);
      const labelParts: string[] = [];

      if (item.proto) {
        labelParts.push(item.proto);
      }
      if (item.info) {
        // Replace newlines with <br/> for Mermaid.
        labelParts.push(item.info.replace(/\n/g, '<br/>'));
      }
      const label = labelParts.join('\\n');

      // Mermaid edge syntax: A -->|label| B
      const edgeLine = label ? `${src} -->|${label}| ${dst}` : `${src} --> ${dst}`;
      lines.push(edgeLine);

      // Record error edges for later styling.
      if (item.is_failure) {
        // Edge indices are zero‑based and correspond to the order they appear.
        errorEdgeIndices.push(lines.length - 2); // -2 because we already pushed the edge line.
      }
    }

    // Apply red styling to error edges.
    errorEdgeIndices.forEach((idx) => {
      lines.push(`linkStyle ${idx} stroke:red,stroke-width:2px`);
    });

    return lines.join('\n');
  }

  /**
   * Renders the Mermaid diagram into the component's container.
   *
   * @returns A promise that resolves when the SVG has been injected.
   *
   * @throws Will log an error if Mermaid rendering fails.
   */
  private async renderDiagram(): Promise<void> {
    const definition = this.buildMermaidDefinition();

    // Mermaid's API is typed as `any`; we cast to satisfy TypeScript.
    const { mermaidAPI } = mermaid as any;

    return new Promise<void>((resolve) => {
      mermaidAPI.render(
        'flowDiagramSvg',
        definition,
        (svgCode: string) => {
          if (this.mermaidContainer) {
            this.mermaidContainer.nativeElement.innerHTML = svgCode;
            // Apply the current zoom level after rendering.
            this.applyZoom();
          }
          resolve();
        },
        this.mermaidContainer?.nativeElement
      );
    });
  }

  /**
   * Applies the current `zoomLevel` to the diagram canvas using CSS transforms.
   *
   * This method is called after each zoom operation and after the diagram is rendered.
   */
  private applyZoom(): void {
    if (this.diagramCanvas) {
      const scale = `scale(${this.zoomLevel})`;
      this.diagramCanvas.nativeElement.style.transform = scale;
      this.diagramCanvas.nativeElement.style