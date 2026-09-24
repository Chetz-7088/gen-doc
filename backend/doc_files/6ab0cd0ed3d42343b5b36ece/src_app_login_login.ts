/**
 * @fileoverview
 * Angular component responsible for handling user authentication via a login form.
 *
 * This component renders a reactive form with `username` and `password` fields,
 * validates user input, communicates with the {@link AuthService} to perform
 * authentication, and provides user feedback through Angular Material snack bars.
 *
 * The component also resolves the source code URL from the environment configuration
 * by stripping the `/api` segment.
 *
 * @module src/app/login/login
 */

import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import {
  FormControl,
  FormGroup,
  Validators,
  ReactiveFormsModule,
} from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { MatSnackBar, MatSnackBarModule } from '@angular/material/snack-bar';
import { HttpClientModule } from '@angular/common/http';
import { environment } from '../../environments/environment';
import { notif } from '../lib/notif';

/**
 * LoginComponent
 *
 * Presents a login form, validates input, and delegates authentication to {@link AuthService}.
 * Upon successful login, the user is redirected to the home page; otherwise, appropriate
 * error messages are displayed.
 *
 * @example
 * 
 * <app-login></app-login>
 * 
 */
@Component({
  selector: 'app-login',
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatSnackBarModule,
    HttpClientModule,
  ],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class LoginComponent {
  /** Reactive form group containing username and password controls. */
  login_form: FormGroup;

  /** Flag indicating a username validation error. */
  usernameError: boolean = false;

  /** Flag indicating a password validation error. */
  passwordError: boolean = false;

  /** URL used to retrieve source code information, derived from environment config. */
  srcCodeUrl = environment.callTraceUrl;

  /**
   * Constructs the component and initializes the reactive form.
   *
   * @param router - Angular router for navigation after successful login.
   * @param authService - Service handling authentication API calls.
   * @param snackBar - Material snack bar service for user notifications.
   */
  constructor(
    private router: Router,
    private authService: AuthService,
    private snackBar: MatSnackBar,
  ) {
    // Initialize the reactive form with required validators.
    this.login_form = new FormGroup({
      username: new FormControl(null, Validators.required),
      password: new FormControl(null, Validators.required),
    });
  }

  /**
   * Removes the `/api` segment from a given URL.
   *
   * @param url - The original URL containing the `/api` segment.
   * @returns The URL with `/api` stripped out.
   *
   * @example
   * 
   * const cleanUrl = this._getSrcCodeUrl('https://example.com/api/v1');
   * // cleanUrl === 'https://example.com/v1'
   * 
   */
  private _getSrcCodeUrl(url: string): string {
    return url.replace('/api', '');
  }

  /**
   * Angular lifecycle hook that runs after component initialization.
   *
   * It normalizes the source code URL by removing the `/api` segment.
   */
  ngOnInit(): void {
    this.srcCodeUrl = this._getSrcCodeUrl(this.srcCodeUrl);
  }

  // onClickLogin() {
  //   if (this.login_form.invalid) return;
  //
  //   const { username, password } = this.login_form.value;
  //
  //   this.usernameError = false;
  //   this.passwordError = false;
  //
  //   this.authService.login(username, password).subscribe({
  //     next: (isLoggedIn) => {
  //       console.log("inside login method");
  //       if (isLoggedIn) {
  //         notif(this.snackBar, 'Login successful');
  //         this.router.navigate(['/home']);
  //       } else {
  //         this.usernameError = true;
  //         this.passwordError = true;
  //         notif(this.snackBar, 'Invalid credentials!');
  //       }
  //     },
  //     error: (err) => {
  //       console.error('Login failed:', err);
  //       notif(this.snackBar, 'Server error. Please try again later.');
  //     },
  //   });
  // }

  /**
   * Handles the login button click event.
   *
   * Validates the form, invokes the authentication service, and processes the response.
   * Displays contextual notifications based on success or specific error conditions.
   *
   * @throws Will log an error to the console if the authentication request fails.
   *
   * @example
   * 
   * <button (click)="onClickLogin()">Login</button>
   * 
   */
  onClickLogin(): void {
    // Abort if the form is invalid.
    if (this.login_form.invalid) return;

    // Extract form values.
    const { username, password } = this.login_form.value;

    // Reset error flags.
    this.usernameError = false;
    this.passwordError = false;

    // Attempt login via the AuthService.
    this.authService.login(username, password).subscribe({
      next: (isLoggedIn) => {
        // NOTE: The original conditional handling is commented out.
        // The current implementation always treats the response as successful.
        notif(this.snackBar, 'Login Successful');
        this.router.navigate(['/home']);
      },
      error: (err) => {
        console.error('Login failed:', err);
        const msg = err?.error?.message;

        // Provide specific feedback based on error message content.
        if (msg?.toLowerCase().includes('user')) {
          this.usernameError = true;
          notif(this.snackBar, 'User not found');
        } else if (msg?.toLowerCase().includes('password')) {
          this.passwordError = true;
          notif(this.snackBar, 'Incorrect password');
        } else {
          notif(this.snackBar, 'Invalid credentials');
        }
      },
    });
  }
}