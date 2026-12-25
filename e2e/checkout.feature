Feature: Buying a piece
  A visitor fills a bag as a guest, and pays nothing: the shop is a demonstration.

  Scenario: A guest's bag follows them into a new account and becomes an order
    Given a guest has added "aubergine-silk-saree" in size "Free Size" to the bag
    When they go to the checkout
    And they create an account
    And they enter their phone number and address
    And they place the order
    Then the order is confirmed
    And the bag is empty

  Scenario Outline: The checkout explains a wrong detail and does not go on
    Given a guest has added "aubergine-silk-saree" in size "Free Size" to the bag
    When they go to the checkout
    And they create an account
    And they enter the phone number "<phone>" and PIN code "<pin>"
    Then the checkout stays on step <step>

    Examples:
      | phone      | pin    | step |
      | 12345      | 500032 | 1    |
      | 9876543210 | 5000   | 2    |
      | 9876543210 | 012345 | 2    |
