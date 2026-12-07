@spg @team_web_platforms_c
Feature: Private Market Benchmarks Chart
  As a QE on the WPC team
  I want to change each available filter dropdown once
  So that I can verify that the chart updates after each change

  @ui_web @priority_high @automated
  Scenario: Verify the chart updates after two changes to the same control
    Given User is logged into MI
    And I go to the "Private Market Benchmarks" page
    And I wait for the current page to finish loading
    And I open the collapsed sections on the page
    Then every available filter dropdown should update the chart after one change
