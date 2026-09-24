/**
 * @file login.spec.ts
 * @description Unit tests for the {@link LoginComponent}. This spec verifies that the component
 * can be instantiated within the Angular testing environment.
 *
 * The tests are written using Angular's TestBed utilities and Jasmine's BDD syntax.
 *
 * @example
 * // Run the tests with the Angular CLI:
 * //   ng test --include=src/app/login/login.spec.ts
 */

import { ComponentFixture, TestBed } from '@angular/core/testing';
import { LoginComponent } from './login';

/**
 * Test suite for the {@link LoginComponent}.
 *
 * @group LoginComponent
 */
describe('Login', () => {
  /** The component instance under test. */
  let component: LoginComponent;
  /** The fixture providing access to the component's DOM and debugging utilities. */
  let fixture: ComponentFixture<LoginComponent>;

  /**
   * Asynchronously configures the testing module and creates the component fixture before each test.
   *
   * @returns {Promise<void>} A promise that resolves when the test environment is ready.
   * @throws {Error} If the component fails to compile or instantiate.
   */
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      // Import the component directly; Angular's standalone component support allows this.
      imports: [LoginComponent],
    }).compileComponents();

    // Create the component fixture and retrieve the component instance.
    fixture = TestBed.createComponent(LoginComponent);
    component = fixture.componentInstance;
    // Trigger initial data binding.
    fixture.detectChanges();
  });

  /**
   * Verifies that the `LoginComponent` instance is created successfully.
   *
   * @example
   * // The expectation should pass if the component is instantiated without errors.
   * expect(component).toBeTruthy();
   */
  it('should create', () => {
    expect(component).toBeTruthy();
  });
});