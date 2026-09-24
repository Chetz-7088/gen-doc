/**
 * Payload Details component for the 5G Network flow diagram.
 *
 * This component retrieves and displays detailed information about a specific
 * packet payload. It reads a serialized {@link PacketDetailRequest} from
 * `sessionStorage`, requests the payload details from the
 * {@link FlowDiagramService}, and presents the data in a flattened key/value
 * format suitable for rendering in the template.
 *
 * The component handles loading states, error reporting, and provides utility
 * methods for formatting values and navigating back to the flow diagram view.
 *
 * @module src/app/home/five-g-network/flow-diagram/payload-details/payload-details
 */

import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import {
  FlowDiagramService,
  PacketDetailRequest,
} from '../flow-diagram.service';

/**
 * Represents a single entry in the flattened payload details.
 *
 * @property {string} key   The dot‑notation path to the value (e.g., `header.source`).
 * @property {any}    value The raw value associated with the key.
 */
interface DetailEntry {
  key: string;
  value: any;
}

/**
 * Component responsible for displaying detailed payload information.
 *
 * The component reads a {@link PacketDetailRequest} from session storage,
 * fetches the corresponding packet details via {@link FlowDiagramService},
 * and presents the data in a user‑friendly format.
 *
 * @implements {OnInit}
 */
@Component({
  selector: 'app-payload-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './payload-details.html',
})
export class PayloadDetails implements OnInit {
  /** The request object used to fetch packet details, or `null` if unavailable. */
  request: PacketDetailRequest | null = null;

  /** Indicates whether a request to the backend is in progress. */
  loading = false;

  /** Human‑readable error message, or `null` when no error exists. */
  error: string | null = null;

  /** Raw response data received from the backend. */
  responseData: any = null;

  /** Flattened list of key/value pairs derived from `responseData`. */
  entries: DetailEntry[] = [];

  /**
   * Constructs the component.
   *
   * @param router               Angular router used for navigation.
   * @param flowDiagramService   Service providing API calls for flow diagram data.
   */
  constructor(
    private router: Router,
    private flowDiagramService: FlowDiagramService,
  ) {}

  /**
   * Angular lifecycle hook called after component construction.
   *
   * Retrieves the serialized {@link PacketDetailRequest} from session storage,
   * validates it, and initiates the payload detail fetch.
   *
   * @throws Will set {@link error} if the request cannot be retrieved or parsed.
   */
  ngOnInit(): void {
    const stored = sessionStorage.getItem('payload_detail_request');

    if (!stored) {
      this.error =
        'No payload detail request found. Please go back and click on an edge.';
      return;
    }

    try {
      this.request = JSON.parse(stored) as PacketDetailRequest;
    } catch {
      this.error = 'Invalid payload detail request data.';
      return;
    }

    this.fetchPayloadDetails();
  }

  /**
   * Initiates an HTTP request to fetch detailed packet information.
   *
   * The method updates {@link loading}, clears previous errors and entries,
   * and processes the observable response. On success, it stores the raw
   * response and flattens it for display. On failure, it records an error
   * message and logs the issue to the console.
   *
   * @private
   */
  private fetchPayloadDetails(): void {
    if (!this.request) {
      return;
    }

    this.loading = true;
    this.error = null;
    this.entries = [];

    this.flowDiagramService
      .fetchPacketDetail(this.request)
      .subscribe({
        next: (res: any) => {
          this.loading = false;
          this.responseData = res;
          this.entries = this.flattenObject(res);
        },
        error: (err: any) => {
          this.loading = false;
          this.error =
            err?.message ??
            'Failed to fetch payload details.';
          console.error('get_packet_detail failed:', err);
        },
      });
  }

  /**
   * Recursively flattens a nested object into an array of {@link DetailEntry}.
   *
   * Each nested property is represented using dot‑notation keys (e.g.,
   * `parent.child.grandchild`). Arrays are treated as leaf values.
   *
   * @param obj        The object to flatten. May be `null` or `undefined`.
   * @param parentKey  The accumulated key path for recursion (default: empty string).
   * @returns          An array of flattened key/value entries.
   */
  private flattenObject(
    obj: any,
    parentKey = '',
  ): DetailEntry[] {
    const result: DetailEntry[] = [];

    if (obj === null || obj === undefined) {
      return result;
    }

    if (typeof obj !== 'object') {
      return [{ key: parentKey || 'value', value: obj }];
    }

    for (const key of Object.keys(obj)) {
      const newKey = parentKey ? `${parentKey}.${key}` : key;
      const value = obj[key];

      if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
        result.push(...this.flattenObject(value, newKey));
      } else {
        result.push({ key: newKey, value });
      }
    }

    return result;
  }

  /**
   * Formats a value for display in the UI.
   *
   * - `null`, `undefined`, or empty strings are rendered as an em dash (`—`).
   * - Objects are stringified with pretty‑print indentation.
   * - Primitive values are converted to strings.
   *
   * @param value The value to format.
   * @returns     A string representation suitable for rendering.
   */
  formatValue(value: any): string {
    if (value === null || value === undefined || value === '') {
      return '—';
    }

    if (typeof value === 'object') {
      return JSON.stringify(value, null, 2);
    }

    return String(value);
  }

  /**
   * Re‑fetches the payload details, preserving the current request.
   *
   * Typically bound to a UI refresh action.
   */
  refresh(): void {
    this.fetchPayloadDetails();
  }

  /**
   * Navigates back to the flow diagram view.
   *
   * The navigation path mirrors the route used for the diagram component.
   */
  goBack(): void {
    this.router.navigate(['/home/5g-core/flow-diagram']);
  }
}