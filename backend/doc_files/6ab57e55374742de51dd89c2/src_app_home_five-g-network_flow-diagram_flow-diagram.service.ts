/**
 * @fileoverview
 * Service responsible for communicating with the Five‑G Network backend to retrieve
 * detailed packet information required by the flow‑diagram component.
 *
 * The service builds a `FormData` payload from a {@link PacketDetailRequest} and
 * performs an authenticated HTTP POST request to the `/get_packet_detail` endpoint.
 *
 * @module src/app/home/five-g-network/flow-diagram/flow-diagram.service
 */

import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { AuthService } from '../../../services/auth.service';

/**
 * Shape of the request payload required by the backend to fetch packet details.
 *
 * @export
 * @interface PacketDetailRequest
 * @property {string} filename - Name of the pcap file stored on the server.
 * @property {string} proto - Protocol identifier (e.g., "tcp", "udp").
 * @property {string} frame_number - Frame number within the pcap file to query.
 */
export interface PacketDetailRequest {
  filename: string;
  proto: string;
  frame_number: string;
}

/**
 * Service that provides methods for retrieving packet details from the Five‑G Network API.
 *
 * @export
 * @class FlowDiagramService
 * @example
 * 
 * const request: PacketDetailRequest = {
 *   filename: 'capture.pcap',
 *   proto: 'tcp',
 *   frame_number: '42'
 * };
 *
 * flowDiagramService.fetchPacketDetail(request).subscribe(data => {
 *   console.log('Packet detail:', data);
 * });
 * 
 */
@Injectable({
  providedIn: 'root',
})
export class FlowDiagramService {
  /** Base URL for the Five‑G Network API, taken from the environment configuration. */
  private readonly baseUrl = environment.fiveGNetworkUrl;

  /**
   * Creates an instance of FlowDiagramService.
   *
   * @param {HttpClient} http - Angular HTTP client used for making API calls.
   * @param {AuthService} authService - Service providing the current access token.
   */
  constructor(
    private http: HttpClient,
    private authService: AuthService
  ) {}

  /**
   * Generates HTTP headers containing the Bearer token required for authentication.
   *
   * @private
   * @returns {HttpHeaders} Headers with the `Authorization` field set.
   * @throws {Error} If the access token cannot be retrieved from {@link AuthService}.
   */
  private getHeaders(): HttpHeaders {
    const token = this.authService.getAccessToken();
    if (!token) {
      throw new Error('Access token is missing; cannot set Authorization header.');
    }
    return new HttpHeaders({
      Authorization: `Bearer ${token}`,
    });
  }

  /**
   * Sends a request to the backend to obtain detailed information about a specific packet.
   *
   * The method builds a `FormData` object from the supplied {@link PacketDetailRequest},
   * attaches authentication headers, and performs a POST request to the
   * `${baseUrl}/get_packet_detail` endpoint. The response is logged to the console
   * for debugging purposes and then emitted as an observable.
   *
   * @param {PacketDetailRequest} request - Object containing filename, protocol, and frame number.
   * @returns {Observable<any>} Observable emitting the server response.
   *
   * @example
   * 
   * const req: PacketDetailRequest = {
   *   filename: 'trace.pcap',
   *   proto: 'udp',
   *   frame_number: '10'
   * };
   *
   * flowDiagramService.fetchPacketDetail(req).subscribe(response => {
   *   // handle packet detail data
   * });
   * 
   *
   * @throws {Error} Propagates any HTTP errors encountered during the request.
   */
  fetchPacketDetail(request: PacketDetailRequest): Observable<any> {
    const formData = new FormData();
    formData.append('filename', request.filename);
    formData.append('proto', request.proto);
    formData.append('frame_number', request.frame_number);

    return this.http
      .post<any>(
        `${this.baseUrl}/get_packet_detail`,
        formData,
        { headers: this.getHeaders() }
      )
      .pipe(
        tap((res) =>
          console.log('get_packet_detail response:', res)
        )
      );
  }
}