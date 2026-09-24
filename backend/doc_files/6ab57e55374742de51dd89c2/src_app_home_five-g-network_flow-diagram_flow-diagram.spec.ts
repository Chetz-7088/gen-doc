/**
 * @fileoverview
 * Unit tests for the {@link FlowDiagram} component.
 *
 * This spec verifies that the component can be instantiated without errors.
 *
 * @module src/app/home/five-g-network/flow-diagram/flow-diagram.spec
 */

import { ComponentFixture, TestBed } from '@angular/core/testing';
import { FlowDiagram } from './flow-diagram';

/**
 * Test suite for the {@link FlowDiagram} component.
 *
 * @example
 *   // Run with Angular CLI:
 *   // ng test --include=src/app/home/five-g-network/flow-diagram/flow-diagram.spec.ts
 */
describe('FlowDiagram', () => {
  /** Instance of the component under test. */
  let component: FlowDiagram;
  /** Test fixture providing access to the component's DOM and debugging utilities. */
  let fixture: ComponentFixture<FlowDiagram>;

  /**
   * Asynchronous setup that configures the testing module and creates the component instance.
   *
   * @returns {Promise<void>} A promise that resolves when the test environment is ready.
   * @throws {Error} If the testing module fails to compile.
   */
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FlowDiagram],
    }).compileComponents();

    fixture = TestBed.createComponent(FlowDiagram);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  /**
   * Basic sanity check to ensure the component instance was created successfully.
   *
   * @returns {void}
   */
  it('should create', () => {
    expect(component).toBeTruthy();
  });
});