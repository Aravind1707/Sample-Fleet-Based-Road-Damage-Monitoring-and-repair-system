describe('Road Damage Monitor E2E', () => {
  it('visits home page and shows login form', () => {
    cy.visit('/')
    cy.contains('Road Damage Monitor')
    cy.get('input[placeholder="Username"]').should('exist')
    cy.get('input[placeholder="Password"]').should('exist')
  })

  it('logs in with valid credentials', () => {
    cy.visit('/')
    cy.get('input[placeholder="Username"]').type('testuser')
    cy.get('input[placeholder="Password"]').type('testpass123')
    cy.get('button[type="submit"]').click()
    cy.contains('Routes', { timeout: 5000 })
  })

  it('shows map after login', () => {
    cy.visit('/')
    cy.get('input[placeholder="Username"]').type('testuser')
    cy.get('input[placeholder="Password"]').type('testpass123')
    cy.get('button[type="submit"]').click()
    cy.get('.leaflet-container', { timeout: 5000 }).should('exist')
  })

  it('shows route list after login', () => {
    cy.visit('/')
    cy.get('input[placeholder="Username"]').type('testuser')
    cy.get('input[placeholder="Password"]').type('testpass123')
    cy.get('button[type="submit"]').click()
    cy.contains('Routes', { timeout: 5000 }).should('exist')
  })
})
